from django.db import migrations


def add_opple_u3_specs(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    u3 = products.filter(slug="opple-u3-track-30w", product_type__category__slug="track-lights")
    product = u3.first()
    if product is None:
        return

    u3.update(description=(
        "The OPPLE U3 is a 30W LED track spotlight for accent lighting, "
        "available in white and black. The U Track 3 series includes 20W and 30W models "
        "and lists 4000K and 5700K colour temperatures with a rated life of 20,000 hours."
    ))
    specs = apps.get_model("catalogue", "ProductSpec").objects.using(alias)
    for position, (label, value) in enumerate((
        ("Series wattages", "20W and 30W"),
        ("Colour temperature", "4000K and 5700K"),
        ("Rated lifetime", "20,000 hours"),
    ), start=1):
        specs.update_or_create(
            product_id=product.pk, label=label, defaults={"value": value, "sort_order": position},
        )


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0019_axe_options_and_p3_hero")]
    operations = [migrations.RunPython(add_opple_u3_specs, migrations.RunPython.noop)]
