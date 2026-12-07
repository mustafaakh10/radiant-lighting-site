"""Load the starting catalogue (23 ranges) and homepage content.

    python manage.py seed_catalogue           # first run on an empty database
    python manage.py seed_catalogue --reset   # wipe catalogue tables and load again

Safe to re-run: existing products (matched by slug) are left alone unless --reset is given.
The approved Mini COB 3W update is applied once.
"""
import json
from pathlib import Path

from django.core.files.images import ImageFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F
from django.utils.text import slugify
from wagtail.images.models import Image
from wagtail.models import Site

from apps.catalogue.models import (Application, Category, ColourTemperature, Finish, Product, ProductImage, ProductOption, ProductSpec,
                                   ProductType, ProductVariant, Promo)
from apps.core.models import HeroSlide, SiteContent

SEED = Path(__file__).resolve().parents[2] / "seed"

APPS = [("homes", "Homes", "home", "tulip"), ("offices", "Offices", "office", "rayzen-linear"), ("retail", "Retail", "retail", "track-decor"),
        ("hospitality", "Hospitality", "hospitality", "linea-3"), ("outdoor-facades", "Outdoor & facades", "outdoor", "trail")]
CCTS = [("warm", "Warm 3000K"), ("neutral", "Neutral 4000K"), ("cool", "Cool 6000K"), ("tunable", "Tunable white"), ("colour", "Colour / RGB")]
FINISHES = [("White", "#F2F0EB"), ("Black", "#1E1E1D"), ("Silver", "#C8CBCE")]
ABOUT = ("Radiant Lighting is led by Mohammad Akhtar, who worked with Philips, Signify and GE Lighting on projects from the GCC to "
         "Europe before bringing that experience home to Multan. Today we distribute Philips, Osram and NVC, supply commercial, "
         "industrial and infrastructure projects, and design a range of our own.")
NEW_IN = "The latest additions to the range: high-CRI laser blades, miniature spotlights, track lights and garden lighting."


class Command(BaseCommand):
    help = "Load the starting Radiant Lighting catalogue and homepage content."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete catalogue data first.")

    def image(self, name, title=None):
        if not name:
            return None
        found = Image.objects.filter(title=title or name).first()
        if found:
            return found
        path = SEED / "img" / f"{name}.webp"
        if not path.exists():
            self.stderr.write(f"  missing image {path.name}")
            return None
        with path.open("rb") as fh:
            img = Image(title=title or name)
            img.file.save(path.name, ImageFile(fh, name=path.name), save=False)
            img.save()
        return img

    def seed_decor_track_images(self, finishes, reset):
        installed_title = "Decor Series — Black installed"
        if not reset and Image.objects.filter(title=installed_title).exists():
            return
        product = Product.objects.get(slug="decor-track")
        photos = (
            ("black-detail", "Decor Series — Black close-up", "Black"),
            ("black-installed", installed_title, "Black"),
            ("black-retail", "Decor Series — Black retail", "Black"),
            ("white-installed", "Decor Series — White installed", "White"),
            ("white-detail", "Decor Series — White close-up", "White"),
        )
        for position, (filename, title, finish) in enumerate(photos):
            image = self.image(f"decor-track-{filename}", title)
            if image is None:
                raise CommandError(f"Missing bundled Decor Series image: {filename}")
            ProductImage.objects.update_or_create(product=product, image=image, defaults={
                "finish": finishes[finish],
                "kind": ProductImage.ROOM,
                "is_visualisation": True,
                "sort_order": position - len(photos),
            })
            if position == 0:
                Product.objects.filter(pk=product.pk).update(cutout=image)

    def seed_stretch_ceiling_details(self, reset):
        product = Product.objects.get(slug="stretch-ceiling", product_type__category__slug="stretch-ceilings")
        for label, value in (
            ("Quote basis", "Calculated per square foot (sq ft)"),
            ("Included", "Installation and fitting, LED modules, stretch fabric, wooden box and power supply"),
        ):
            ProductSpec.objects.get_or_create(product=product, label=label, defaults={
                "value": value, "sort_order": product.specs.count(),
            })

        hero_title = "Stretch Ceiling — Sculptural lounge"
        if not reset and Image.objects.filter(title=hero_title).exists():
            return
        photos = (
            ("sculptural-lounge", hero_title),
            ("retail-showroom", "Stretch Ceiling — Retail showroom"),
            ("warm-living-room", "Stretch Ceiling — Warm living room"),
        )
        for position, (filename, title) in enumerate(photos):
            image = self.image(f"stretch-ceiling-{filename}", title)
            if image is None:
                raise CommandError(f"Missing bundled Stretch Ceiling image: {filename}")
            ProductImage.objects.update_or_create(product=product, image=image, defaults={
                "kind": ProductImage.ROOM,
                "is_visualisation": True,
                "sort_order": position - len(photos),
            })
            if position == 0:
                Product.objects.filter(pk=product.pk).update(cutout=image)

    def seed_eagle_series_gallery(self, reset):
        product = Product.objects.get(slug="eagle-series", product_type__category__slug="downlights")
        studio_title = "Eagle Series — Three-quarter studio view"
        if not reset and Image.objects.filter(title=studio_title).exists():
            return
        photos = (
            ("three-quarter", studio_title),
            ("front", "Eagle Series — Front view"),
            ("low-angle", "Eagle Series — Low-angle view"),
            ("rear", "Eagle Series — Rear heat sink"),
        )
        for position, (filename, title) in enumerate(photos, start=1):
            image = self.image(f"eagle-series-{filename}", title)
            if image is None:
                raise CommandError(f"Missing bundled Eagle Series image: {filename}")
            ProductImage.objects.update_or_create(product=product, image=image, defaults={
                "kind": ProductImage.DETAIL,
                "is_visualisation": True,
                "sort_order": -1 if position == 1 else position,
            })
            if position == 1 and product.cutout and product.cutout.title == "umbra-cob-downlight":
                Product.objects.filter(pk=product.pk).update(cutout=image)

    def seed_solar_street_light_photos(self, slug, filename, studio_title, installed_title, reset):
        product = Product.objects.get(slug=slug)
        if not reset and Image.objects.filter(title=studio_title).exists():
            return
        photos = (
            ("studio", studio_title, ProductImage.DETAIL),
            ("installed", installed_title, ProductImage.ROOM),
        )
        for position, (role, title, kind) in enumerate(photos):
            image = self.image(f"{filename}-{role}", title)
            if image is None:
                raise CommandError(f"Missing bundled street light photo: {filename}-{role}")
            ProductImage.objects.get_or_create(
                product=product, image=image, defaults={"kind": kind, "sort_order": position},
            )
            if position == 0 and not product.cutout_id:
                product.cutout = image
                product.save(update_fields=["cutout"])

    def seed_product_photos(self, slug, photos, reset, filename_prefix=None):
        hero_title = photos[0][1]
        if not reset and Image.objects.filter(title=hero_title).exists():
            return
        product = Product.objects.get(slug=slug)
        for position, (role, title, kind) in enumerate(photos, start=-len(photos)):
            image = self.image(f"{filename_prefix or slug}-{role}", title)
            if image is None:
                raise CommandError(f"Missing bundled {slug} photo: {role}")
            ProductImage.objects.get_or_create(
                product=product, image=image, defaults={"kind": kind, "sort_order": position},
            )
            if position == -len(photos):
                product.cutout = image
                product.save(update_fields=["cutout"])

    def seed_cylinder_specs(self, product, data):
        original_descriptions = {
            "phoenix": (
                "A surface-mounted cylinder downlight in matte black, for ceilings that cannot be cut "
                "and spaces that want the fitting on show."
            ),
            "convex": "A compact surface-mounted cylinder downlight, 15W.",
        }
        original_description = original_descriptions[product.slug]
        if product.description == original_description:
            product.description = data["desc"]
            product.save(update_fields=["description"])

        for position, (label, value) in enumerate(data["base"]):
            ProductSpec.objects.get_or_create(
                product=product, label=label, defaults={"value": value, "sort_order": position},
            )

    def split_linea_products(self):
        linea = Product.objects.select_for_update().get(slug="linea")
        variants = {
            variant.label: variant for variant in linea.variants.select_related("image")
        }
        head_counts = (1, 2, 3, 5, 10, 15)
        labels = ["1 head" if count == 1 else f"{count} heads" for count in head_counts]
        if set(variants) - {"4 heads"} != set(labels):
            return

        ProductVariant.objects.filter(product=linea, label="4 heads").delete()
        applications = list(linea.applications.all())
        finishes = list(linea.finishes.all())
        temperatures = list(linea.colour_temperatures.all())
        options = list(linea.options.all())
        specs = list(linea.specs.all())
        first_position = linea.sort_order
        Product.objects.filter(sort_order__gt=first_position).update(sort_order=F("sort_order") + len(labels) - 1)

        for position, (count, label) in enumerate(zip(head_counts, labels), start=first_position):
            variant = variants[label]
            dot_label = f"{count}-Dot"
            product = linea if count == 3 else Product(
                slug=f"linea-{count}-dot",
                product_type=linea.product_type,
                location=linea.location,
                variant_label=linea.variant_label,
                warranty=linea.warranty,
                is_new=linea.is_new,
                is_published=linea.is_published,
            )
            product.name = f"Linea {dot_label}"
            product.short = f"Recessed laser blade · {variant.details}" if variant.details else "Recessed laser blade"
            head_description = "one head" if count == 1 else f"{count} heads"
            product.description = f"Black aluminium recessed laser blade with {head_description}."
            product.sort_order = position
            product.cutout = variant.image
            product.save()

            ProductVariant.objects.filter(pk=variant.pk).update(product=product, is_default=True, sort_order=0)
            if count == 3:
                continue
            product.applications.set(applications)
            product.finishes.set(finishes)
            product.colour_temperatures.set(temperatures)
            product.save()
            ProductOption.objects.bulk_create([
                ProductOption(product=product, name=option.name, values=option.values, sort_order=option.sort_order)
                for option in options if not option.only_for or label in option.only_list()
            ])
            ProductSpec.objects.bulk_create([
                ProductSpec(product=product, label=spec.label, value=spec.value, sort_order=spec.sort_order)
                for spec in specs
            ])

    def handle(self, *args, reset=False, **opts):
        self.seed_catalogue(reset)
        call_command("import_mini_cob", SEED / "mini-cob-3w", once=not reset, stdout=self.stdout)

    @transaction.atomic
    def seed_catalogue(self, reset):
        data = json.loads((SEED / "products.json").read_text())
        if reset:
            for m in (Promo, ProductVariant, ProductOption, ProductSpec, Product, ProductType, Category, Application, ColourTemperature, Finish):
                m.objects.all().delete()

        finishes = {n: Finish.objects.get_or_create(name=n, defaults={"swatch": c, "sort_order": i})[0] for i, (n, c) in enumerate(FINISHES)}
        ccts = {s: ColourTemperature.objects.get_or_create(slug=s, defaults={"name": n, "sort_order": i})[0] for i, (s, n) in enumerate(CCTS)}
        apps = {}
        for i, (slug, name, key, img) in enumerate(APPS):
            a, made = Application.objects.get_or_create(slug=slug, defaults={"name": name, "sort_order": i})
            if made or not a.cutout:
                a.cutout = self.image(img); a.save()
            apps[key] = a

        cats, types = {}, {}
        for i, c in enumerate(data["categories"]):
            cat, _ = Category.objects.get_or_create(slug=c["id"], defaults={"name": c["label"], "sort_order": i,
                                                                               "show_on_home": c["id"] != "power-accessories"})
            if not cat.cutout and c.get("img"):
                cat.cutout = self.image(c["img"]); cat.save()
            cats[c["id"]] = cat
            for j, sub in enumerate(c["subs"]):
                types[sub] = ProductType.objects.get_or_create(slug=slugify(sub), defaults={"name": sub, "category": cat, "sort_order": j})[0]

        made_n = 0
        for i, p in enumerate(data["products"]):
            existing_product = Product.objects.filter(slug=p["id"]).first()
            if existing_product:
                if p["id"] in {"phoenix", "convex"}:
                    self.seed_cylinder_specs(existing_product, p)
                continue
            prod = Product(name=p["name"], slug=p["id"], product_type=types[p["sub"]], location=p.get("loc") or "indoor",
                           short=p["short"], description=p["desc"], variant_label=p["vlabel"], warranty=p.get("warranty", ""),
                           is_new=bool(p.get("isNew")), sort_order=i, cutout=self.image(p.get("img")))
            prod.save()
            if p.get("installed_primary") and prod.cutout:
                ProductImage.objects.create(
                    product=prod, image=prod.cutout, kind=ProductImage.ROOM,
                    is_visualisation=True, sort_order=0,
                )
            for position, (filename, kind) in enumerate(p.get("gallery", [])):
                image = self.image(filename)
                if image is None:
                    raise CommandError(f"Missing bundled gallery image: {filename}")
                ProductImage.objects.create(product=prod, image=image, kind=kind, sort_order=position)
            prod.applications.set([apps[a] for a in p.get("app", []) if a in apps])
            prod.finishes.set([finishes[f] for f in p.get("fin", []) if f in finishes])
            prod.colour_temperatures.set([ccts[c] for c in p.get("cct", []) if c in ccts])
            prod.save()  # ParentalManyToManyField values are only written on save
            default = p.get("def", 0)
            k = 0
            for vi, v in enumerate(p["v"]):
                label, variant_data, details = v[0], v[1], v[2] if len(v) > 2 else ""
                model = v[3] if len(v) > 3 else ""
                img = self.image(v[4]) if len(v) > 4 and v[4] else None
                rows = variant_data.items() if isinstance(variant_data, dict) else [(None, variant_data)]
                for fin, _ignored in rows:
                    ProductVariant.objects.create(product=prod, label=label, finish=finishes.get(fin) if fin else None,
                                                  details=details, model_no=model, image=img,
                                                  is_default=(vi == default and k == 0), sort_order=k)
                    k += 1
            only = []
            if p.get("optsFor"):
                only = [p["v"][n][0] for n in p["optsFor"]]
            for oi, (name, values, *specific_labels) in enumerate(p.get("opts", [])):
                labels = specific_labels[0] if specific_labels else only
                ProductOption.objects.create(product=prod, name=name, values=", ".join(values), only_for=", ".join(labels), sort_order=oi)
            for si, (label, value) in enumerate(p.get("base", [])):
                ProductSpec.objects.create(product=prod, label=label, value=value, sort_order=si)
            made_n += 1

        self.split_linea_products()
        self.seed_decor_track_images(finishes, reset)
        self.seed_stretch_ceiling_details(reset)
        self.seed_eagle_series_gallery(reset)
        self.seed_product_photos("phoenix", (
            ("glow", "Phoenix — Warm glow close-up", ProductImage.ROOM),
            ("cutout", "Phoenix — Black cylinder cutout", ProductImage.DETAIL),
            ("ceiling", "Phoenix — Ceiling installation", ProductImage.ROOM),
        ), reset)
        self.seed_product_photos("convex", (
            ("glow", "Convex — Warm glow close-up", ProductImage.ROOM),
            ("cutout", "Convex — White cylinder cutout", ProductImage.DETAIL),
            ("corridor", "Convex — Corridor installation", ProductImage.ROOM),
        ), reset)
        self.seed_solar_street_light_photos(
            "aluminium-body-solar-street-light-500w", "solar-street-light-500w",
            "500W Solar Street Light — Dual product view", "500W Solar Street Light — Daytime installation", reset,
        )
        self.seed_solar_street_light_photos(
            "solar-split-panel-street-light-300w", "solar-300w",
            "300W Solar Split Panel Street Light — Product view",
            "300W Solar Split Panel Street Light — Nighttime installation", reset,
        )

        for slug, filename, title in (
            ("magnetic-foldable-head-linear-6w", "mt-foldable-6", "Magnetic LED Foldable Head Linear 6W"),
            ("magnetic-foldable-head-linear-12w", "mt-foldable-12", "Magnetic LED Foldable Head Linear 12W"),
            ("magnetic-head-linear-12w", "mt-head-12", "Magnetic LED Head Linear 12W"),
            ("magnetic-head-linear-18w", "mt-head-18", "Magnetic LED Head Linear 18W"),
            ("magnetic-linear-12w", "mt-linear-12", "Magnetic LED Linear 12W"),
            ("magnetic-linear-24w", "mt-linear-24", "Magnetic LED Linear 24W"),
        ):
            self.seed_product_photos(slug, (("hero", title, ProductImage.ROOM),), reset, filename_prefix=filename)

        self.seed_product_photos("magnetic-light-driver-100w", (
            ("hero", "Magnetic Light Driver — Product cutout", ProductImage.DETAIL),
        ), reset, filename_prefix="mt-driver")

        self.seed_product_photos("magnetic-pendant-light", (
            ("7w", "Magnetic Pendant Light — 7W", ProductImage.ROOM),
        ), reset, filename_prefix="mt-pendant")
        self.seed_product_photos("magnetic-pendant-light-12w", (
            ("12w", "Magnetic Pendant Light — 12W", ProductImage.ROOM),
        ), reset, filename_prefix="mt-pendant")

        self.seed_product_photos("flash-trio-spike-light-7w", (
            ("hero", "Trio Series 7W — Product view", ProductImage.ROOM),
        ), reset, filename_prefix="trio-spike")

        self.seed_product_photos("linea-5-dot", (
            ("hero", "Linea 5-Dot — Installed view", ProductImage.ROOM),
            ("cutout", "Linea 5-Dot — Product cutout", ProductImage.DETAIL),
        ), reset, filename_prefix="linea5")

        for count in (10, 15):
            self.seed_product_photos(f"linea-{count}-dot", (
                ("hero", f"Linea {count}-Dot — Installed view", ProductImage.ROOM),
                ("cutout", f"Linea {count}-Dot — Product cutout", ProductImage.DETAIL),
            ), reset, filename_prefix=f"linea{count}")

        if not Promo.objects.exists():
            Promo.objects.create(title="The Linea collection", link_text="Shop Linea", product=Product.objects.get(slug="linea"), position=5)
            Promo.objects.create(title="Strip & profile systems", link_text="Shop profiles", category=cats["profiles"], position=13, sort_order=1)

        site = SiteContent.load(request_or_site=Site.objects.get(is_default_site=True))
        if reset:
            site.slides.all().delete()
            site.feature_title, site.feature_eyebrow, site.feature_text, site.feature_link = "New in", "Just arrived", NEW_IN, None
        if not site.about_text:
            site.about_text = ABOUT
        if not site.feature_text:
            site.feature_text = NEW_IN
        site.save()
        if reset:
            site.feature_products.clear()
        if not site.slides.exists():
            for i, (title, text, url, fb) in enumerate([("Lighting for\nmodern homes", "Shop residential", "/spaces/homes/", "warm"),
                                                         ("Specified for\ncommercial projects", "Get trade pricing", "/#commercial", "cool"),
                                                         ("Outdoor and\ngarden lighting", "Shop outdoor", "/outdoor/", "warm")]):
                HeroSlide.objects.create(site=site, title=title, link_text=text, link_url=url, fallback=fb, sort_order=i)
        self.stdout.write(self.style.SUCCESS(f"Loaded {made_n} new product ranges ({Product.objects.count()} in total)."))
