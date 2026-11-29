from django.db import migrations


def name_eagle_series(apps, schema_editor):
    products = apps.get_model("catalogue", "Product").objects.using(schema_editor.connection.alias)
    products.filter(slug="umbra-cob-downlight", product_type__category__slug="downlights").update(
        slug="eagle-series",
        name="Eagle Series COB Downlight",
        description=(
            "The Eagle Series is a round recessed COB downlight with a black aluminium body and a deeply set "
            "light source. Its black reflector gives the fitting a clean, defined appearance in the ceiling. "
            "Choose 7W or 12W."
        ),
    )


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0004_decor_track_closeup_hero")]
    operations = [migrations.RunPython(name_eagle_series, migrations.RunPython.noop)]
