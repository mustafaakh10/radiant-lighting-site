from django.db import migrations


def move_rayzen_series(apps, schema_editor):
    alias = schema_editor.connection.alias
    category = apps.get_model("catalogue", "Category").objects.using(alias).filter(slug="downlights").first()
    if category is None:
        return

    rayzen_type, _ = apps.get_model("catalogue", "ProductType").objects.using(alias).get_or_create(
        slug="rayzen-series", defaults={"name": "Rayzen Series", "category_id": category.pk, "sort_order": 3}
    )
    apps.get_model("catalogue", "Product").objects.using(alias).filter(
        slug__in=("rayzen-linear", "rayzen-square"),
        product_type__category_id=category.pk,
        product_type__slug="laser-blades",
    ).update(product_type_id=rayzen_type.pk)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0006_cob_studio_heroes")]
    operations = [migrations.RunPython(move_rayzen_series, migrations.RunPython.noop)]
