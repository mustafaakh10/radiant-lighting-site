from django.db import migrations
from django.db.models import Min


def set_axe_hero(apps, schema_editor):
    alias = schema_editor.connection.alias
    product = apps.get_model("catalogue", "Product").objects.using(alias).filter(
        slug="flash-axe-spike-light-7w",
        product_type__category__slug="spike-lights",
        cutout__isnull=False,
    ).first()
    if product is None:
        return

    images = apps.get_model("catalogue", "ProductImage").objects.using(alias)
    gallery = images.filter(product_id=product.pk)
    first_position = gallery.aggregate(first=Min("sort_order"))["first"]
    hero = gallery.filter(image_id=product.cutout_id).first()
    if hero is None:
        hero = images.model(product_id=product.pk, image_id=product.cutout_id)
    hero.kind = "room"
    hero.sort_order = min(first_position or 0, 0) - 1
    hero.save(using=alias)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0022_alter_productvariant_finish_and_more")]
    operations = [migrations.RunPython(set_axe_hero, migrations.RunPython.noop)]
