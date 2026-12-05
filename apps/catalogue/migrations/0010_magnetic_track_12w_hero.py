from django.db import migrations
from django.db.models import Min


def use_full_frame_track_photo(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    product = products.filter(
        slug="magnetic-track-light-12w",
        product_type__category__slug="magnetic-track-lights",
        cutout__isnull=False,
    ).first()
    if product is None:
        return

    gallery = apps.get_model("catalogue", "ProductImage").objects.using(alias).filter(product_id=product.pk)
    first_position = gallery.aggregate(first=Min("sort_order"))["first"]
    lead = gallery.filter(image_id=product.cutout_id).first()
    if lead is None:
        lead = gallery.model(product_id=product.pk, image_id=product.cutout_id)
    lead.kind = "room"
    lead.sort_order = min(first_position or 0, 0) - 1
    lead.save(using=alias)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0009_phoenix_glow_hero")]
    operations = [migrations.RunPython(use_full_frame_track_photo, migrations.RunPython.noop)]
