from django.db import migrations


def restore_decor_card_finishes(apps, schema_editor):
    alias = schema_editor.connection.alias
    product = apps.get_model("catalogue", "Product").objects.using(alias).filter(
        slug="decor-track", product_type__category__slug="track-lights",
    ).first()
    if product is None:
        return

    variants = apps.get_model("catalogue", "ProductVariant").objects.using(alias)
    finish_ids = variants.filter(
        product_id=product.pk, finish__name__in=("White", "Black"),
    ).values_list("finish_id", flat=True).distinct()
    links = product._meta.get_field("finishes").remote_field.through.objects.using(alias)
    for finish_id in finish_ids:
        links.get_or_create(product_id=product.pk, finish_id=finish_id)


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0016_u3_full_frame_and_new_label")]
    operations = [migrations.RunPython(restore_decor_card_finishes, migrations.RunPython.noop)]
