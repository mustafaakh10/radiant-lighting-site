from django.db import migrations


def split_magnetic_pendant(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    variants = apps.get_model("catalogue", "ProductVariant").objects.using(alias)
    pendant = products.filter(
        slug="magnetic-pendant-light", product_type__category__slug="magnetic-track-lights",
    ).first()
    if pendant is None:
        return
    wider_variant = variants.filter(product_id=pendant.pk, label="12W").first()
    if wider_variant is None:
        return

    wider, created = products.get_or_create(
        slug="magnetic-pendant-light-12w",
        defaults={
            "name": "Magnetic Pendant Light 12W",
            "short": "Black cylindrical pendant · 12W",
            "description": "A 12W suspended black cylindrical pendant for magnetic track lighting systems.",
            "product_type_id": pendant.product_type_id,
            "variant_label": "Wattage",
            "location": pendant.location,
            "sort_order": pendant.sort_order,
            "is_published": pendant.is_published,
        },
    )
    if created:
        wider.finishes.set(pendant.finishes.all())
        specs = apps.get_model("catalogue", "ProductSpec").objects.using(alias)
        specs.bulk_create([
            specs.model(product_id=wider.pk, label=spec.label, value=spec.value, sort_order=spec.sort_order)
            for spec in specs.filter(product_id=pendant.pk)
        ])
    variants.filter(pk=wider_variant.pk).update(product_id=wider.pk, sort_order=0, is_default=True)
    products.filter(pk=pendant.pk).update(
        name="Magnetic Pendant Light 7W",
        short="Black cylindrical pendant · 7W",
        description="A 7W suspended black cylindrical pendant for magnetic track lighting systems.",
    )


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0011_combine_magnetic_drivers")]
    operations = [migrations.RunPython(split_magnetic_pendant, migrations.RunPython.noop)]
