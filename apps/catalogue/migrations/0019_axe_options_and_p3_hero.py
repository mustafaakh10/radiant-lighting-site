from django.db import migrations
from django.db.models import Min


def update_catalogue(apps, schema_editor):
    alias = schema_editor.connection.alias
    products = apps.get_model("catalogue", "Product").objects.using(alias)
    variants = apps.get_model("catalogue", "ProductVariant").objects.using(alias)
    axe_products = products.filter(product_type__category__slug="spike-lights")
    axe = axe_products.filter(slug="flash-axe-spike-light-7w").first()
    if axe is not None:
        axe_products.filter(pk=axe.pk).update(
            name="Axe Series LED Spike Light",
            short="7W / 12W / 20W · 3000K warm white · IP67",
            description="Ground-mounted LED spike light for highlighting plants and landscape features. "
                        "Available in 7W, 12W and 20W, all with 3000K warm white light and an IP67 rating.",
        )
        for position, (label, details) in enumerate((
            ("12W", "Aluminium body"),
            ("20W", "Dark grey aluminium body · Push-in spike for easy installation"),
        ), start=1):
            source = axe_products.filter(slug=f"flash-axe-spike-light-{label.lower()}").first()
            if source is None:
                continue
            for variant in variants.filter(product_id=source.pk, label=label):
                variants.filter(pk=variant.pk).update(
                    product_id=axe.pk, sort_order=position, is_default=False,
                    image_id=variant.image_id or source.cutout_id,
                    details=variant.details or details,
                )
            axe_products.filter(pk=source.pk).update(is_published=False)

    p3 = products.filter(
        slug="opple-p3-track-30w", product_type__category__slug="track-lights",
        cutout__isnull=False,
    ).first()
    if p3 is not None:
        gallery = apps.get_model("catalogue", "ProductImage").objects.using(alias).filter(product_id=p3.pk)
        first_position = gallery.aggregate(first=Min("sort_order"))["first"]
        lead = gallery.filter(image_id=p3.cutout_id).first()
        if lead is None:
            lead = gallery.model(product_id=p3.pk, image_id=p3.cutout_id)
        lead.kind = "room"
        lead.sort_order = min(first_position or 0, 0) - 1
        lead.save(using=alias)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0018_spike_light_details")]
    operations = [migrations.RunPython(update_catalogue, migrations.RunPython.noop)]
