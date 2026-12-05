from django.db import migrations


def combine_magnetic_drivers(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias).filter(
        product_type__category__slug="magnetic-track-lights"
    )
    driver = products.filter(slug="magnetic-light-driver-100w").first()
    other = products.filter(slug="magnetic-light-driver-200w").first()
    if driver is None or other is None:
        return

    variants = apps.get_model("catalogue", "ProductVariant").objects.using(alias)
    if not variants.filter(product_id=driver.pk, label="200W").exists():
        variants.filter(product_id=other.pk, label="200W").update(
            product_id=driver.pk, is_default=False, sort_order=1,
        )
    products.filter(pk=driver.pk).update(
        name="Magnetic Light Driver",
        short="Magnetic lighting driver · 100W / 200W",
        description="A driver for magnetic track lighting systems, available in 100W and 200W.",
        cutout_id=driver.cutout_id or other.cutout_id,
    )
    products.filter(pk=other.pk).update(is_published=False)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0010_magnetic_track_12w_hero")]
    operations = [migrations.RunPython(combine_magnetic_drivers, migrations.RunPython.noop)]
