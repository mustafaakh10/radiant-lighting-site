from django.db import migrations


def add_decor_benefits(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    decor = products.filter(slug="decor-track", product_type__category__slug="track-lights")
    product = decor.first()
    if product is None:
        return

    decor.filter(short="Track spotlight · 10 / 20 / 30W · CRI >90").update(
        short="Adjustable COB track spotlight · 10 / 20 / 30W",
    )
    decor.filter(description=(
        "Adjustable COB track spotlight with CRI above 90, available in black and white. "
        "Aim it at shelves, artwork and displays, and move it whenever the layout changes."
    )).update(description=(
        "Aim the adjustable COB spotlight at shelves, artwork or displays, and reposition it along the "
        "track as your layout changes. The 30W model pairs a bright, focused beam with flicker-free light, "
        "an aluminium body and a sturdy track adapter. Available in black and white."
    ))
    apps.get_model("catalogue", "ProductSpec").objects.using(alias).filter(
        product_id=product.pk, label="CRI", value="Ra > 90",
    ).delete()
    apps.get_model("catalogue", "ProductVariant").objects.using(alias).filter(
        product_id=product.pk, label="30W", details="",
    ).update(details="24° beam · Flicker-free · Aluminium body · CRI >80 (product label)")
    options = apps.get_model("catalogue", "ProductOption").objects.using(alias).filter(product_id=product.pk)
    colour = options.filter(name="Colour temperature", values="3000K, 4000K, 6000K", only_for="").first()
    if colour is not None:
        options.filter(pk=colour.pk).update(only_for="10W, 20W")
        options.get_or_create(
            product_id=product.pk, name="Colour temperature", only_for="30W",
            defaults={"values": "3000K, 4000K", "sort_order": (colour.sort_order or 0) + 1},
        )


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0014_unpublish_linea_four_dot")]
    operations = [migrations.RunPython(add_decor_benefits, migrations.RunPython.noop)]
