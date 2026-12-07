from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image as PillowImage
from wagtail.images.models import Image

from django.core.management import CommandError, call_command
from django.test import TestCase

from apps.catalogue.models import Product, ProductType


class CatalogueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_catalogue", verbosity=0)

    def test_every_page_renders(self):
        urls = ["/", "/products/", "/products/new/", "/outdoor/", "/spaces/homes/", "/search/?q=strip", "/sitemap.xml", "/robots.txt"]
        urls += [p.get_absolute_url() for p in Product.objects.all()]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_category_filter(self):
        r = self.client.get("/products/profiles/")
        self.assertEqual(r.context["count"], 3)
        self.assertContains(r, "Straight Profiles")
        self.assertNotContains(r, "Rayzen Linear")

    def test_finish_and_type_filters_combine(self):
        r = self.client.get("/products/", {"type": "rayzen-series", "finish": [str(Product.objects.get(slug="rayzen-linear").finishes.get(name="White").pk)]})
        names = {c["product"].name for c in r.context["cells"]}
        self.assertEqual(names, {"Rayzen Linear", "Rayzen Square"})

    def test_product_families_scope_the_catalogue(self):
        track_type = ProductType.objects.get(slug="track-spotlights")
        magnetic_type = ProductType.objects.create(
            category=track_type.category, name="Magnetic Track Spotlights", slug="magnetic-track-spotlights",
        )
        magnetic_url = "/products/families/magnetic-track-lights/"
        self.assertEqual(self.client.get(magnetic_url).context["count"], 15)
        magnetic = Product.objects.create(
            name="Magnetic Spotlight", product_type=magnetic_type, short="Magnetic track fixture.",
        )
        expected = {
            "cob-spotlights": {"downlights"},
            "cylinder-lights": {"downlights"},
            "track-lights": {"track-lights"},
            "magnetic-track-lights": {"track-lights", "magnetic-track-lights"},
            "strip-profile-lights": {"strip-rope", "profiles"},
            "laser-blades": {"downlights"},
            "stretch-ceilings": {"stretch-ceilings"},
        }
        catalogue = self.client.get("/products/")
        for family, categories in expected.items():
            with self.subTest(family=family):
                url = f"/products/families/{family}/"
                self.assertContains(catalogue, f'href="{url}"', count=3)
                response = self.client.get(url, {"location": "indoor"})
                products = [cell["product"] for cell in response.context["cells"]]
                self.assertEqual({product.category.slug for product in products}, categories)
                self.assertEqual(magnetic in products, family == "magnetic-track-lights")
        smd_url = "/products/families/smd/"
        self.assertContains(catalogue, f'href="{smd_url}"', count=3)
        self.assertTrue(ProductType.objects.filter(category__slug="smd").exists())
        response = self.client.get(smd_url)
        self.assertContains(response, "<h1>SMD</h1>")
        self.assertContains(response, "No products are listed in this category yet.")
        self.assertEqual(response.context["count"], 0)
        self.assertEqual(self.client.get("/products/families/unknown/").status_code, 404)

    def test_solar_street_lights_show_the_split_panel_product(self):
        catalogue = self.client.get("/products/")
        url = "/products/families/solar-street-lights/"
        self.assertContains(catalogue, f'href="{url}"', count=3)
        response = self.client.get(url)
        self.assertEqual(response.context["count"], 6)
        self.assertContains(response, "300W Solar Split Panel Street Light")
        self.assertContains(response, "500W Aluminium Body Solar Street Light")
        for series, watts, capacity, rating in (
            ("Octa", 150, 10, "IP67"), ("Octa", 200, 15, "IP67"),
            ("Energy", 300, 30, "IP65"), ("Energy", 400, 45, "IP65"),
        ):
            with self.subTest(series=series, watts=watts):
                slug = f"{series.lower()}-{watts}w-all-in-one-solar-street-light"
                model = Product.objects.get(slug=slug)
                self.assertContains(response, model.name)
                self.assertEqual(model.price_label, "Price on request")
                listing = self.client.get(model.get_absolute_url())
                self.assertContains(listing, f"3.2 V / {capacity} Ah")
                self.assertContains(listing, rating)
                self.assertContains(listing, "Photo coming soon")
        product = Product.objects.get(slug="solar-split-panel-street-light-300w")
        self.assertEqual(product.location, Product.OUTDOOR)
        self.assertEqual(product.price_label, "Price on request")
        page = self.client.get(product.get_absolute_url())
        self.assertEqual(product.cutout.title, "300W Solar Split Panel Street Light — Product view")
        self.assertEqual([photo["kind"] for photo in page.context["pics"]], ["cut", "room"])
        self.assertEqual(page.context["pics"][0]["src"], product.cutout.get_rendition("max-1200x1200|format-webp").url)
        self.assertContains(response, product.cutout.get_rendition("max-700x700|format-webp").url)
        for value in ("160 lm/W", "105 W", "12–14 hours", "2-year warranty"):
            self.assertContains(page, value)

    def test_500w_solar_street_light_shows_its_own_specifications(self):
        product = Product.objects.get(slug="aluminium-body-solar-street-light-500w")
        self.assertEqual(product.location, Product.OUTDOOR)
        self.assertEqual(product.price_label, "Price on request")
        page = self.client.get(product.get_absolute_url())
        self.assertEqual(product.cutout.title, "500W Solar Street Light — Dual product view")
        photos = page.context["pics"]
        self.assertEqual([photo["kind"] for photo in photos], ["cut", "room"])
        self.assertEqual(photos[0]["src"], product.cutout.get_rendition("max-1200x1200|format-webp").url)
        catalogue = self.client.get("/products/families/solar-street-lights/")
        self.assertContains(catalogue, product.cutout.get_rendition("max-700x700|format-webp").url)
        for value in ("Sanan", "Sinowatt", "Jinko", "12–15 hours", "Constant lighting"):
            self.assertContains(page, value)

    def test_rayzen_products_stay_available_outside_the_laser_blades_family(self):
        family = self.client.get("/products/families/laser-blades/")
        for slug, name in (("rayzen-linear", "Rayzen Linear"), ("rayzen-square", "Rayzen Square")):
            self.assertNotContains(family, name)
            self.assertContains(self.client.get(f"/products/downlights/{slug}/"), name)

    def test_magnetic_track_products_have_no_prices_and_use_matched_images(self):
        products = Product.objects.filter(product_type__category__slug="magnetic-track-lights")
        self.assertEqual(products.count(), 15)
        self.assertFalse(products.filter(variants__price__isnull=False).exists())
        heroes = {
            "magnetic-foldable-head-linear-6w", "magnetic-foldable-head-linear-12w",
            "magnetic-head-linear-12w", "magnetic-head-linear-18w",
            "magnetic-linear-12w", "magnetic-linear-24w", "magnetic-light-driver-100w",
            "magnetic-pendant-light", "magnetic-pendant-light-12w",
        }
        self.assertEqual(set(products.filter(cutout__isnull=False).values_list("slug", flat=True)), heroes)
        wide = products.get(slug="magnetic-linear-24w")
        page = self.client.get(wide.get_absolute_url())
        self.assertEqual(page.context["pics"][0]["src"], wide.cutout.get_rendition("max-1200x1200|format-webp").url)
        self.assertContains(self.client.get("/products/families/magnetic-track-lights/"),
                            wide.cutout.get_rendition("max-700x700|format-webp").url)
        for product in products.filter(product_type__slug="magnetic-fixtures").exclude(slug__startswith="magnetic-pendant-light"):
            self.assertEqual(product.options.get(name="Colour temperature").value_list(), ["3000K", "4000K"])

    def test_magnetic_pendants_have_separate_pages_and_matching_heroes(self):
        catalogue = self.client.get("/products/families/magnetic-track-lights/")
        for watts, slug in ((7, "magnetic-pendant-light"), (12, "magnetic-pendant-light-12w")):
            with self.subTest(watts=watts):
                pendant = Product.objects.get(slug=slug)
                page = self.client.get(pendant.get_absolute_url())
                self.assertContains(page, f"<h1>Magnetic Pendant Light {watts}W</h1>")
                self.assertEqual([option["label"] for option in page.context["data"]["variants"]], [f"{watts}W"])
                self.assertEqual(pendant.price_label, "Price on request")
                self.assertIn(f"mt-pendant-{watts}w", page.context["pics"][0]["src"])
                self.assertContains(catalogue, pendant.cutout.get_rendition("fill-700x700|format-webp").url)

    def test_magnetic_driver_has_both_wattages_and_a_shared_hero(self):
        driver = Product.objects.get(slug="magnetic-light-driver-100w")
        page = self.client.get(driver.get_absolute_url())
        self.assertContains(page, "<h1>Magnetic Light Driver</h1>")
        self.assertEqual(driver.cutout.title, "Magnetic Light Driver — Product cutout")
        self.assertEqual(page.context["pics"][0]["src"], driver.cutout.get_rendition("max-1200x1200|format-webp").url)
        self.assertEqual([option["label"] for option in page.context["data"]["variants"]], ["100W", "200W"])
        self.assertRedirects(self.client.get("/products/magnetic-track-lights/magnetic-light-driver-200w/"),
                             driver.get_absolute_url(), status_code=301)

    def test_spike_lights_show_four_outdoor_flash_models(self):
        family = self.client.get("/products/families/spike-lights/")
        self.assertEqual(family.context["count"], 4)
        for series, watts in (("axe", 7), ("trio", 7), ("axe", 12), ("axe", 20)):
            with self.subTest(series=series, watts=watts):
                product = Product.objects.get(slug=f"flash-{series}-spike-light-{watts}w")
                self.assertEqual(product.location, Product.OUTDOOR)
                self.assertEqual(product.name, f"{series.title()} Series LED Spike Light {watts}W")
                self.assertEqual(product.variants.get().label, f"{watts}W")
                self.assertContains(family, product.name)
                page = self.client.get(product.get_absolute_url())
                self.assertContains(page, "3000K (warm white)")
                self.assertContains(page, "IP65" if series == "trio" else "IP67")
                self.assertEqual(product.specs.filter(label="Housing", value="Aluminium").exists(),
                                 (series, watts) != ("axe", 7))

    def test_catalogue_browses_by_family_and_keeps_sorting(self):
        catalogue = self.client.get("/products/")
        self.assertContains(catalogue, 'aria-label="Product categories"')
        self.assertNotContains(catalogue, "Filter by")
        self.assertNotContains(catalogue, "data-fopen")
        url = "/products/families/strip-profile-lights/"
        response = self.client.get(url, {"sort": "name", "category": "profiles"})
        self.assertNotContains(response, 'aria-label="Product categories"')
        self.assertContains(response, f'id="catalogueSort" method="get" action="{url}"')
        self.assertContains(response, 'type="hidden" name="category" value="profiles"')
        names = [cell["product"].name for cell in response.context["cells"]]
        self.assertEqual(len(names), 3)
        self.assertEqual(names, sorted(names, key=str.lower))

    def test_decor_track_finish_and_wattage_options(self):
        response = self.client.get("/products/track-lights/decor-track/")
        self.assertEqual(response.status_code, 200)
        variants = response.context["data"]["variants"]
        self.assertEqual([variant["label"] for variant in variants], ["10W", "20W", "30W"])
        for variant in variants:
            self.assertEqual(variant["finishes"], ["Black", "White"])
            self.assertNotIn("price", variant)
            self.assertNotIn("prices", variant)
        self.assertContains(response, "Black, White")

    def test_decor_track_gallery_is_grouped_by_finish(self):
        call_command("seed_catalogue", verbosity=0)
        product = Product.objects.get(slug="decor-track")
        response = self.client.get(product.get_absolute_url())
        gallery = response.context["data"]["pics"]
        self.assertEqual(response.context["data"]["defaultFinish"], "Black")
        self.assertEqual([photo["finish"] for photo in gallery], ["Black"] * 3 + ["White"] * 2)
        self.assertTrue(all(photo.is_visualisation for photo in product.gallery.all()))
        self.assertEqual(product.cutout_id, product.gallery.first().image_id)
        self.assertEqual(product.cutout.title, "Decor Series — Black close-up")
        self.assertEqual(gallery[0]["src"], product.cutout.get_rendition("fill-1200x1200|format-webp").url)
        self.assertNotContains(response, "Visualisation")
        self.assertContains(response, 'data-pic="3" hidden')

    def test_public_pages_hide_prices_and_include_product_inquiries(self):
        for slug in ("opple-35", "mini-cob"):
            product = Product.objects.get(slug=slug)
            response = self.client.get(product.get_absolute_url())
            self.assertContains(response, "Inquire on WhatsApp")
            self.assertContains(response, 'id="p-spec"')
            for text in ('id="price"', '"price"', '"offers"', "PKR", "Order on WhatsApp"):
                self.assertNotContains(response, text)
        for path in ("/", "/products/?sort=low", "/shop-the-room/"):
            response = self.client.get(path)
            for text in ("PKR", "Price on request", "Price: low to high", '"price"'):
                self.assertNotContains(response, text)

    def test_stretch_ceiling_listing_has_custom_design_inquiry(self):
        product = Product.objects.get(slug="stretch-ceiling")
        self.assertEqual(product.name, "Stretch Ceiling")
        response = self.client.get(product.get_absolute_url())
        self.assertContains(response, "Share Your Design on WhatsApp")
        self.assertContains(response, "Ceiling%20dimensions%20and%20shape")
        self.assertContains(response, "Made to your dimensions")
        self.assertContains(response, "Calculated per square foot")
        self.assertContains(response, "Installation and fitting, LED modules, stretch fabric, wooden box and power supply")
        self.assertEqual(product.cutout.title, "Stretch Ceiling — Sculptural lounge")
        self.assertEqual(product.gallery.first().image_id, product.cutout_id)
        self.assertEqual(len(response.context["pics"]), 3)
        self.assertNotContains(response, "Visualisation")
        self.assertEqual([item["label"] for item in response.context["data"]["variants"]],
                         ["Warm White", "Natural White", "Cool White"])

    def test_eagle_series_cob_downlight_has_two_wattages_and_studio_hero(self):
        product = Product.objects.get(slug="eagle-series")
        self.assertEqual(product.name, "Eagle Series COB Downlight")
        self.assertEqual(product.product_type.slug, "cob-spotlights")
        self.assertEqual(product.gallery.first().image_id, product.cutout_id)
        response = self.client.get(product.get_absolute_url())
        self.assertContains(response, "Aluminium")
        self.assertContains(response, "Inquire on WhatsApp")
        self.assertEqual([variant["label"] for variant in response.context["data"]["variants"]], ["7W", "12W"])
        self.assertEqual(product.cutout.title, "Eagle Series — Three-quarter studio view")
        self.assertEqual([photo["kind"] for photo in response.context["pics"]], ["cut", "room"] + ["cut"] * 3)
        self.assertEqual(product.gallery.last().image.title, "Eagle Series — Rear heat sink")

    def test_deep_recessed_black_cob_uses_studio_hero_and_keeps_all_three_photos(self):
        product = Product.objects.get(slug="deep-recessed-black-cob")
        self.assertEqual(product.price_label, "Price on request")
        self.assertEqual(list(product.variants.values_list("label", flat=True)), ["7W", "12W"])
        response = self.client.get(product.get_absolute_url())
        photos = response.context["pics"]
        self.assertEqual([photo["kind"] for photo in photos], ["cut", "cut", "room"])
        self.assertEqual(photos[0]["src"], product.cutout.get_rendition("max-1200x1200|format-webp").url)
        catalogue = self.client.get("/products/families/cob-spotlights/")
        self.assertContains(catalogue, "Deep Recessed Black COB")
        self.assertContains(catalogue, product.cutout.get_rendition("max-700x700|format-webp").url)

    def test_cylinder_lights_include_phoenix_and_convex(self):
        response = self.client.get("/products/families/cylinder-lights/")
        self.assertContains(response, "Phoenix")
        self.assertContains(response, "Convex")

    def test_phoenix_displays_essential_specs_and_keeps_its_retail_variant(self):
        product = Product.objects.get(slug="phoenix")
        product.specs.filter(label="Input voltage").delete()
        call_command("seed_catalogue", verbosity=0)
        self.assertEqual(product.specs.get(label="Input voltage").value, "220–240 V")
        variant = product.variants.get()
        self.assertEqual((variant.label, variant.price, variant.model_no), ("18W", 4699, "RL-PX18-BK"))
        page = self.client.get(product.get_absolute_url())
        for value in ("COB LED", "Die-cast aluminium", "220–240 V", "IP20",
                      "3000K / 4000K / 6500K", "2-year replacement warranty"):
            self.assertContains(page, value)
        for value in ("STSDLED-R110", "STSDLED-S150", "40° / 50° / 75°"):
            self.assertNotContains(page, value)

    def test_phoenix_uses_the_warm_glow_hero_and_keeps_the_gallery(self):
        product = Product.objects.get(slug="phoenix")
        page = self.client.get(product.get_absolute_url())
        self.assertEqual(product.cutout.title, "Phoenix — Warm glow close-up")
        self.assertEqual([photo["kind"] for photo in page.context["pics"]], ["room", "cut", "room"])
        self.assertEqual(page.context["pics"][0]["src"], product.cutout.get_rendition("fill-1200x1200|format-webp").url)
        self.assertContains(self.client.get("/products/families/cylinder-lights/"),
                            product.cutout.get_rendition("fill-700x700|format-webp").url)

    def test_convex_uses_full_frame_glow_on_the_card_and_product_page(self):
        product = Product.objects.get(slug="convex")
        page = self.client.get(product.get_absolute_url())
        self.assertEqual(product.cutout.title, "Convex — Warm glow close-up")
        self.assertEqual([photo["kind"] for photo in page.context["pics"]], ["room", "cut", "room"])
        self.assertEqual(page.context["pics"][0]["src"], product.cutout.get_rendition("fill-1200x1200|format-webp").url)
        self.assertContains(self.client.get("/products/families/cylinder-lights/"),
                            product.cutout.get_rendition("fill-700x700|format-webp").url)

    def test_convex_displays_15w_specs_and_keeps_the_retail_variant(self):
        product = Product.objects.get(slug="convex")
        product.specs.filter(label="Light output").delete()
        call_command("seed_catalogue", verbosity=0)
        self.assertEqual(product.specs.get(label="Light output").value, "1,200 lm")
        variant = product.variants.get()
        self.assertEqual((variant.label, variant.price, variant.model_no), ("15W", 2599, "RL-CV15-BK"))
        page = self.client.get(product.get_absolute_url())
        for value in ("SMD LED", "1,200 lm", "Ø160 × 27 mm", "55° / 110°", "IP20", "3000K / 4000K / 6500K"):
            self.assertContains(page, value)

    def test_price_label(self):
        self.assertEqual(Product.objects.get(slug="straight-profiles").price_label, "From PKR 830")
        self.assertEqual(Product.objects.get(slug="opple-35").price_label, "Price on request")
        self.assertEqual(Product.objects.get(slug="phoenix").price_label, "PKR 4,699")

    def test_linea_head_counts_have_separate_listings_and_matching_images(self):
        catalogue = self.client.get("/products/families/laser-blades/")
        for count, price in ((1, 700), (2, 840), (3, 980), (5, 985), (10, 1990), (15, 2950)):
            with self.subTest(count=count):
                slug = "linea" if count == 3 else f"linea-{count}-dot"
                product = Product.objects.get(slug=slug)
                self.assertContains(catalogue, product.name)
                self.assertEqual(product.variants.get().price, price)
                hero_title = f"linea-{count}" if count <= 3 else f"Linea {count}-Dot — Installed view"
                self.assertEqual(product.cutout.title, hero_title)
                page = self.client.get(product.get_absolute_url())
                self.assertEqual(len(page.context["pics"]), 1 if count <= 3 else 2)
                if count > 3:
                    self.assertEqual([photo["kind"] for photo in page.context["pics"]], ["room", "cut"])
                self.assertEqual(len(page.context["data"]["variants"]), 1)
                self.assertContains(page, "Colour temperature")

    def test_linea_four_dot_is_not_public(self):
        self.assertEqual(self.client.get("/products/downlights/linea-4-dot/").status_code, 404)
        self.assertNotContains(self.client.get("/products/families/laser-blades/"), "Linea 4-Dot")

    def test_product_page_seo_and_whatsapp(self):
        r = self.client.get("/products/downlights/linea/")
        self.assertContains(r, '"@type": "Product"')
        self.assertNotContains(r, '"lowPrice"')
        self.assertContains(r, "https://wa.me/923412856432")
        self.assertContains(r, "<title>Linea 3-Dot · Laser Blades · Radiant Lighting</title>", html=False)

    def test_wrong_category_in_url_is_404(self):
        self.assertEqual(self.client.get("/products/profiles/linea/").status_code, 404)

    def test_unpublished_hidden(self):
        Product.objects.filter(slug="linea").update(is_published=False)
        self.assertEqual(self.client.get("/products/downlights/linea/").status_code, 404)
        self.assertNotContains(self.client.get("/products/"), ">Linea 3-Dot<")


    def test_mini_cob_import_updates_existing_product_and_uses_studio_hero(self):
        product = Product.objects.get(slug="mini-cob")
        product.cutout = Image.objects.get(title="mini-cob")
        product.name = "Mini COB 1″"
        product.save()
        product.gallery.all().delete()
        product.variants.update(label="1-inch", price=320, details="2W")
        product.specs.filter(label="Material").update(label="Body", value="Aluminium, black")
        legacy_image_id = product.cutout_id
        unrelated = Product.objects.get(slug="linea")
        with TemporaryDirectory() as images, TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            with self.assertRaisesMessage(CommandError, "one approved image named installed"):
                call_command("import_mini_cob", images)
            product.refresh_from_db()
            self.assertEqual(product.cutout_id, legacy_image_id)

            for name in ("installed", "front", "rear", "cutout", "wardrobe"):
                size = (60, 30) if name == "cutout" else (40, 40)
                PillowImage.new("RGBA", size, (0, 0, 0, 0)).save(Path(images) / f"{name}.png")
            call_command("import_mini_cob", images)
            first_count = Image.objects.count()
            call_command("import_mini_cob", images)
            self.assertEqual(Image.objects.count(), first_count)

            product.refresh_from_db()
            self.assertEqual(product.name, "Mini COB")
            self.assertEqual(product.price_label, "PKR 250")
            self.assertEqual(product.variants.get().label, "1.5-inch")
            self.assertEqual(product.specs.get(label="Material").value, "High-density polycarbonate")
            self.assertEqual(Product.objects.filter(slug="mini-cob").count(), 1)
            self.assertEqual(Product.objects.get(pk=unrelated.pk).updated_at, unrelated.updated_at)
            self.assertTrue(Image.objects.filter(pk=legacy_image_id).exists())
            self.assertEqual(list(product.gallery.values_list("is_visualisation", flat=True)), [
                False, True, False, False, True,
            ])

            page = self.client.get(product.get_absolute_url())
            self.assertNotContains(page, "Visualisation")
            self.assertEqual(len(page.context["pics"]), 5)
            self.assertEqual(product.cutout.title, "Mini COB 3W — Front studio view")
            self.assertEqual([photo["kind"] for photo in page.context["pics"]], ["cut", "room", "cut", "cut", "room"])
            self.assertEqual(
                page.context["pics"][0]["src"],
                product.cutout.get_rendition("max-1200x1200|format-webp").url,
            )
            technical = product.gallery.get(sort_order=3).image.get_rendition("max-1200x1200|format-webp")
            self.assertEqual(page.context["pics"][3]["src"], technical.url)
            self.assertEqual(technical.width, 2 * technical.height)
            card = self.client.get("/products/families/cob-spotlights/")
            self.assertContains(card, product.cutout.get_rendition("max-700x700|format-webp").url)
            self.assertNotContains(card, 'class="room-img primary-room"')
            self.assertNotContains(card, "Visualisation")

            product.short = "Edited in Wagtail"
            product.save(update_fields=["short"])
            call_command("import_mini_cob", images, once=True)
            product.refresh_from_db()
            self.assertEqual(product.short, "Edited in Wagtail")


class SeoTests(TestCase):
    def test_robots_and_sitemap(self):
        r = self.client.get("/robots.txt")
        self.assertIn("Sitemap:", r.content.decode())
        self.assertIn("Disallow: /admin/", r.content.decode())
        with self.settings(SITE_NOINDEX=True):
            self.assertIn("Disallow: /\n", self.client.get("/robots.txt").content.decode())
        x = self.client.get("/sitemap.xml").content.decode()
        for path in ("/about/", "/contact/", "/projects/", "/shop-the-room/"):
            self.assertIn(path, x)

    def test_canonical_drops_query_and_search_noindex(self):
        html = self.client.get("/products/?location=indoor").content.decode()
        self.assertIn('rel="canonical" href="http://testserver/products/"', html)
        self.assertIn('property="og:image"', html)
        self.assertIn("noindex", self.client.get("/search/?q=x").content.decode())
        with self.settings(SITE_URL="https://radiantlighting.pk"):
            self.assertIn('href="https://radiantlighting.pk/about/"', self.client.get("/about/").content.decode())


class GuideTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_catalogue", verbosity=0)
        call_command("seed_guides", verbosity=0)

    def test_guide_pages_and_links(self):
        from apps.guides.models import Guide
        self.assertEqual(self.client.get("/guides/").status_code, 200)
        self.assertEqual(self.client.get("/guides/?topic=buying").status_code, 200)
        g = Guide.objects.get(slug="how-many-downlights-per-room")
        html = self.client.get(g.get_absolute_url()).content.decode()
        self.assertIn('"@type": "Article"', html)
        self.assertIn("Products mentioned", html)
        self.assertIn("/guides/", self.client.get("/").content.decode())
        self.assertIn("/guides/how-many-downlights-per-room/", self.client.get("/sitemap.xml").content.decode())
        p = g.products.first()
        self.assertNotContains(self.client.get(p.get_absolute_url()), "Helpful guides")
        self.assertIn("Helpful guides", self.client.get(p.category.get_absolute_url()).content.decode())

    def test_unpublished_guide_hidden(self):
        from apps.guides.models import Guide
        Guide.objects.filter(slug="lighting-a-shop").update(is_published=False)
        self.assertEqual(self.client.get("/guides/lighting-a-shop/").status_code, 404)
