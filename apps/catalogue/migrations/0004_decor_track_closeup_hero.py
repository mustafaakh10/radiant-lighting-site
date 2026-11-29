from django.db import migrations
from django.db.models import Min


def promote_black_closeup(apps, schema_editor):
    db = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(db)
    product = products.filter(slug="decor-track", product_type__category__slug="track-lights").first()
    if product is None:
        return

    gallery = apps.get_model("catalogue", "ProductImage").objects.using(db).filter(product=product)
    closeup = gallery.filter(image__title="Decor Series — Black close-up", finish__name="Black").first()
    if closeup is None:
        return

    first_order = gallery.aggregate(first=Min("sort_order"))["first"]
    gallery.filter(pk=closeup.pk).update(sort_order=(first_order or 0) - 1)
    products.filter(pk=product.pk).update(cutout_id=closeup.image_id)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0003_productimage_finish")]
    operations = [migrations.RunPython(promote_black_closeup, migrations.RunPython.noop)]
