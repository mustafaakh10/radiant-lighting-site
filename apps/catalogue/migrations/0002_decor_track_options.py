from django.db import migrations


def update_decor_track(apps, schema_editor):
    db = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(db)
    product = products.filter(slug="decor-track", product_type__category__slug="track-lights").first()
    if product is None:
        return

    finishes = apps.get_model("catalogue", "Finish").objects.using(db)
    black = finishes.filter(name="Black").first() or finishes.create(name="Black", swatch="#1E1E1D")
    white = finishes.filter(name="White").first() or finishes.create(name="White", swatch="#F2F0EB")
    product.finishes.add(black, white)

    variants = apps.get_model("catalogue", "ProductVariant").objects.using(db).filter(product=product)
    for index, label in enumerate(("10W", "20W", "30W")):
        black_variant = variants.filter(label=label, finish=black).first()
        if black_variant is None:
            legacy = variants.filter(label=label, finish__isnull=True).first()
            if legacy is not None:
                legacy.finish = black
                legacy.save(using=db, update_fields=["finish"])
            else:
                variants.create(product=product, label=label, finish=black, sort_order=index * 2)
        if not variants.filter(label=label, finish=white).exists():
            variants.create(product=product, label=label, finish=white, sort_order=index * 2 + 1)

    products.filter(pk=product.pk, short="Track spotlight · 10 / 20W · CRI >90").update(
        short="Track spotlight · 10 / 20 / 30W · CRI >90",
    )
    products.filter(
        pk=product.pk,
        description="COB track spotlight with CRI above 90 in a black body. Aim it at shelves, artwork and displays, and move it whenever the layout changes.",
    ).update(
        description="Adjustable COB track spotlight with CRI above 90, available in black and white. Aim it at shelves, artwork and displays, and move it whenever the layout changes.",
    )
    apps.get_model("catalogue", "ProductSpec").objects.using(db).filter(
        product=product, label="Body", value="Black",
    ).update(label="Available finishes", value="Black, White")


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0001_initial")]
    operations = [migrations.RunPython(update_decor_track, migrations.RunPython.noop)]
