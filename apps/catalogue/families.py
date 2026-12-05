"""Product families featured in the Products navigation."""

from django.db.models import Q

TRACK = Q(product_type__category__slug="track-lights")
MAGNETIC_TRACK = Q(product_type__category__slug="magnetic-track-lights") | (
    TRACK & Q(product_type__slug__startswith="magnetic-")
)

PRODUCT_FAMILIES = {
    "cob-spotlights": ("COB Spotlights", Q(product_type__slug="cob-spotlights")),
    "smd": ("SMD", Q(product_type__category__slug="smd")),
    "cylinder-lights": ("Cylinder Lights", Q(product_type__slug="cylinder-downlights")),
    "track-lights": ("Track Lights", TRACK & ~MAGNETIC_TRACK),
    "magnetic-track-lights": ("Magnetic Track Lights", MAGNETIC_TRACK),
    "strip-profile-lights": (
        "Strip & Profile Lights",
        Q(product_type__category__slug__in=("strip-rope", "profiles")),
    ),
    "laser-blades": ("Laser Blades", Q(product_type__slug="laser-blades")),
    "spike-lights": ("Spike Lights", Q(product_type__category__slug="spike-lights")),
    "solar-street-lights": ("Solar Street Lights", Q(product_type__category__slug="solar-street-lights")),
    "stretch-ceilings": ("Stretch Ceilings", Q(product_type__category__slug="stretch-ceilings")),
}
