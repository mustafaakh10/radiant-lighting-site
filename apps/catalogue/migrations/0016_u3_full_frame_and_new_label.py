from django.db import migrations, models
from django.db.models import Min


def use_full_frame_u3_photo(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    product = products.filter(
        slug="opple-u3-track-30w",
        product_type__category__slug="track-lights",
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
    dependencies = [("catalogue", "0015_decor_track_benefits")]
    operations = [
        migrations.RunPython(use_full_frame_u3_photo, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="product", name="is_new",
            field=models.BooleanField("Include in New in", default=False),
        ),
    ]
