"""Import the approved Mini COB 3W listing and imagery."""
from hashlib import sha1
from io import BytesIO
from pathlib import Path

from django.core.files.images import ImageFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image as PillowImage
from wagtail.images.models import Image

from apps.catalogue.models import Finish, Product, ProductImage, ProductOption, ProductSpec, ProductType

PHOTOS = (
    ("installed", "Cupboard installation", True),
    ("front", "Front studio view", False),
    ("rear", "Rear studio view", False),
    ("cutout", "Technical cutout", False),
    ("wardrobe", "Wardrobe", True),
    ("niche", "Decorative niche", True),
    ("cabinet", "Display cabinet", True),
    ("retail", "Jewellery or retail display", True),
)


class Command(BaseCommand):
    help = "Import Mini COB 3W from a directory of approved product images."

    def add_arguments(self, parser):
        parser.add_argument("image_dir", type=Path)
        parser.add_argument("--once", action="store_true", help="Skip when this installation image has already been imported.")

    def handle(self, *args, image_dir, once, **options):
        photos = []
        for position, (stem, label, visualisation) in enumerate(PHOTOS):
            files = [
                path for path in image_dir.glob(stem + ".*")
                if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
            ]
            if not files and position >= 4:
                continue
            if len(files) != 1:
                raise CommandError(f"Expected exactly one approved image named {stem} in {image_dir}.")
            path = files[0]
            try:
                content = path.read_bytes()
                with PillowImage.open(BytesIO(content)) as image:
                    image.load()
                    width, height = image.size
                    if image.format not in {"PNG", "JPEG", "WEBP"}:
                        raise ValueError("Expected PNG, JPEG or WebP.")
            except (OSError, ValueError, PillowImage.DecompressionBombError) as error:
                raise CommandError(f"Invalid image {path.name}: {error}") from error
            title = f"Mini COB 3W — {label}"
            digest = sha1(content).hexdigest()
            photos.append((position, stem, path.suffix.lower(), content, title, visualisation, width, height, digest))

        written = []
        try:
            with transaction.atomic():
                if once and Product.objects.filter(slug="mini-cob").exists():
                    _, _, _, _, title, _, _, _, digest = photos[0]
                    if Image.objects.filter(title=title, file_hash=digest).exists():
                        self.stdout.write("Mini COB 3W has already been imported.")
                        return
                product = self.save_product(photos, written)
        except Exception:
            for storage, name in written:
                storage.delete(name)
            raise
        self.stdout.write(self.style.SUCCESS(f"Imported {product.name} at {product.get_absolute_url()}."))

    def save_product(self, photos, written):
        product = Product.objects.select_for_update().filter(slug="mini-cob").first()
        if product is None:
            product_type = ProductType.objects.filter(
                slug="cob-spotlights", category__slug="downlights"
            ).first()
            if product_type is None:
                raise CommandError("Set up the Downlights / COB Spotlights product type first.")
            product = Product(slug="mini-cob", product_type=product_type)
        elif product.variants.count() > 1:
            raise CommandError("Mini COB has multiple existing variants. Review them in Wagtail before importing.")

        product.name = "Mini COB"
        product.location = Product.INDOOR
        product.short = "3W miniature recessed COB spotlight."
        product.description = (
            "A compact 3W recessed COB spotlight for cupboards, wardrobes, display cabinets and decorative niches. "
            "Its miniature 1.5-inch design and black recessed reflector make it suitable for discreet accent "
            "lighting in furniture, residential interiors and commercial displays.\n\n"
            "Available in warm, neutral and white light, as well as red, green and blue."
        )
        product.variant_label = "Size"
        product.is_published = True

        gallery = []
        for position, stem, suffix, content, title, visualisation, width, height, digest in photos:
            name = f"mini-cob-3w-{stem}-{digest[:16]}{suffix}"
            image = Image.objects.filter(file_hash=digest, title=title).first()
            if image is None:
                image = Image(title=title, file_hash=digest, file_size=len(content))
                image.file.save(name, ImageFile(BytesIO(content), name=name), save=False)
                image.width, image.height = width, height
                written.append((image.file.storage, image.file.name))
                image.save()
            gallery.append((position, image, title, visualisation))

        product.cutout = gallery[1][1]
        product.save()
        black = Finish.objects.get_or_create(name="Black", defaults={"swatch": "#1E1E1D"})[0]
        product.finishes.set([black])
        product.save()
        variant = product.variants.first() or product.variants.model(product=product)
        variant.label = "1.5-inch"
        variant.price = 250
        variant.details = ""
        variant.finish = None
        variant.is_default = True
        variant.save()
        ProductOption.objects.update_or_create(
            product=product, name="Colour", defaults={"values": "Warm, Neutral, White, Red, Green, Blue", "only_for": ""}
        )
        if product.specs.filter(label="Material").exists():
            product.specs.filter(label="Body", value="Aluminium, black").delete()
        else:
            product.specs.filter(label="Body", value="Aluminium, black").update(label="Material")
        for position, (label, value) in enumerate((
            ("Power", "3W"),
            ("Material", "High-density polycarbonate"),
            ("Light source", "COB LED"),
            ("Mounting", "Recessed"),
            ("Location", "Indoor"),
        )):
            ProductSpec.objects.update_or_create(product=product, label=label, defaults={"value": value, "sort_order": position})

        for position, image, title, visualisation in gallery:
            kind = ProductImage.ROOM if visualisation else ProductImage.DETAIL
            existing = product.gallery.filter(image__title=title).first()
            entry = existing or ProductImage(product=product)
            entry.image = image
            entry.kind = kind
            entry.is_visualisation = visualisation
            # Put the front studio view first and keep the installed shot in the gallery.
            entry.sort_order = {0: 1, 1: 0}.get(position, position)
            entry.save()
        managed_titles = [f"Mini COB 3W — {label}" for _, label, _ in PHOTOS]
        other_photos = product.gallery.exclude(image__title__in=managed_titles)
        for position, entry in enumerate(other_photos, start=len(PHOTOS)):
            if entry.sort_order != position:
                entry.sort_order = position
                entry.save(update_fields=["sort_order"])
        return product
