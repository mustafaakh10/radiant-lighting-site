from django.db import migrations


def use_studio_heroes(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    gallery = apps.get_model("catalogue", "ProductImage").objects.using(alias)

    for slug, installed_title, studio_title in (
        ("mini-cob", "Mini COB 3W — Cupboard installation", "Mini COB 3W — Front studio view"),
        ("eagle-series", "umbra-cob-downlight", "Eagle Series — Three-quarter studio view"),
    ):
        product = products.filter(slug=slug, cutout__title=installed_title).first()
        if product is None:
            continue
        studio = gallery.filter(product=product, kind="detail", image__title=studio_title).first()
        if studio is None:
            continue
        products.filter(pk=product.pk).update(cutout_id=studio.image_id)
        gallery.filter(pk=studio.pk).update(sort_order=-1)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0005_name_eagle_series")]
    operations = [migrations.RunPython(use_studio_heroes, migrations.RunPython.noop)]
