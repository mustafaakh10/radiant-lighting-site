from django.db import migrations


def trim_spike_light_titles(apps, schema_editor):
    products = apps.get_model("catalogue", "Product").objects.using(schema_editor.connection.alias)
    for series, watts in (("Axe", 7), ("Trio", 7), ("Axe", 12), ("Axe", 20)):
        name = f"{series} Series LED Spike Light {watts}W"
        products.filter(
            slug=f"flash-{series.lower()}-spike-light-{watts}w",
            name=f"Flash Lighting {name}",
        ).update(name=name)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0012_split_magnetic_pendants")]
    operations = [migrations.RunPython(trim_spike_light_titles, migrations.RunPython.noop)]
