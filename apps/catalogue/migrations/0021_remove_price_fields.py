from django.db import migrations


def clear_prices(apps, schema_editor):
    Variant = apps.get_model("catalogue", "ProductVariant")
    Variant.objects.using(schema_editor.connection.alias).update(price=None)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0020_opple_u3_specs")]
    operations = [
        migrations.RunPython(clear_prices, migrations.RunPython.noop),
        migrations.RemoveField(model_name="productvariant", name="price"),
    ]
