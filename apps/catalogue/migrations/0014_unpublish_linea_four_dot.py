from django.db import migrations


def unpublish_linea_four_dot(apps, schema_editor):
    alias = schema_editor.connection.alias
    apps.get_model("catalogue", "Product").objects.using(alias).filter(
        slug="linea-4-dot", product_type__category__slug="downlights",
    ).update(is_published=False)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0013_trim_spike_light_titles")]
    operations = [migrations.RunPython(unpublish_linea_four_dot, migrations.RunPython.noop)]
