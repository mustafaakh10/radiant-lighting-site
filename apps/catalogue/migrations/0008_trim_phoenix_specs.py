from django.db import migrations


EXTENDED_SPECS = (
    ("Luminous efficacy", "100 lm/W"),
    ("Colour consistency", "SDCM <5"),
    ("Power factor", ">0.9"),
    ("Glare control", "Anti-glare trim · Low UGR"),
    ("Driver", "Flicker-free"),
    ("Rated lifetime", "30,000 hours"),
    ("Operating temperature", "−20°C to +45°C"),
    ("Series finishes", "Black / White"),
    ("Beam angles", "Technical summary: 30° / 45° / 75°. Model table: 40° / 50° / 75°. Confirm before ordering."),
    ("STSDLED-R110 · Round", "18W · 1,800 lm · Ø110 × 93 mm"),
    ("STSDLED-R130 · Round", "24W · 2,400 lm · Ø130 × 115 mm"),
    ("STSDLED-R150 · Round", "36W · 3,600 lm · Ø150 × 125 mm"),
    ("STSDLED-S110 · Square", "18W · 1,800 lm · 110 × 110 × 93 mm"),
    ("STSDLED-S130 · Square", "24W · 2,400 lm · 130 × 130 × 115 mm"),
    ("STSDLED-S150 · Square", "36W · 3,600 lm · 150 × 150 × 125 mm"),
)


def remove_extended_phoenix_specs(apps, schema_editor):
    specs = apps.get_model("catalogue", "ProductSpec").objects.using(schema_editor.connection.alias)
    phoenix_specs = specs.filter(product__slug="phoenix")
    for label, value in EXTENDED_SPECS:
        phoenix_specs.filter(label=label, value=value).delete()


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0007_move_rayzen_series")]
    operations = [migrations.RunPython(remove_extended_phoenix_specs, migrations.RunPython.noop)]
