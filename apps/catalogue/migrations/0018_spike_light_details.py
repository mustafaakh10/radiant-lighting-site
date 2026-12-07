from django.db import migrations


def update_spike_light_details(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    specs = apps.get_model("catalogue", "ProductSpec").objects.using(alias)

    for series, watts in (("axe", 7), ("axe", 12), ("axe", 20), ("trio", 7)):
        product = products.filter(slug=f"flash-{series}-spike-light-{watts}w").first()
        if product is None:
            continue

        rating = "IP65" if series == "trio" else "IP67"
        description = f"A {watts}W ground-mounted LED spike light with 3000K warm white light."
        if series == "trio":
            description += " The dark grey aluminium body suits garden beds, pathways and outdoor décor."
        elif watts == 20:
            description += " The dark grey aluminium body and push-in spike make it easy to highlight trees and planting."
        else:
            description += " Use it to pick out plants and landscape features."

        products.filter(pk=product.pk).update(
            short=f"{watts}W · 3000K warm white · {rating}",
            description=description,
        )
        product_specs = specs.filter(product_id=product.pk)
        product_specs.filter(label="IP rating").update(value=rating)
        if series == "trio" or watts == 20:
            specs.get_or_create(
                product_id=product.pk, label="Finish", defaults={"value": "Dark grey", "sort_order": 4},
            )


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0017_restore_decor_card_finishes")]
    operations = [migrations.RunPython(update_spike_light_details, migrations.RunPython.noop)]
