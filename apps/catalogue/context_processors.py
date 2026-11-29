from .families import PRODUCT_FAMILIES
from .models import Category


def navigation(request):
    return {
        "nav_categories": Category.objects.all(),
        "nav_product_families": [(slug, label) for slug, (label, _) in PRODUCT_FAMILIES.items()],
    }
