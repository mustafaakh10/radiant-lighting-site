from django.db import migrations


def promote_phoenix_glow(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    gallery = apps.get_model("catalogue", "ProductImage").objects.using(alias)
    product = products.filter(slug="phoenix", cutout__title="Phoenix — Black cylinder cutout").first()
    if product is None:
        return
    photos = gallery.filter(product_id=product.pk)
    glow = photos.filter(image__title="Phoenix — Warm glow close-up").first()
    if glow is None:
        return
    photos.filter(image_id=product.cutout_id).update(sort_order=-2)
    photos.filter(pk=glow.pk).update(sort_order=-3)
    products.filter(pk=product.pk).update(cutout_id=glow.image_id)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0008_trim_phoenix_specs")]
    operations = [migrations.RunPython(promote_phoenix_glow, migrations.RunPython.noop)]
