from struct import unpack

from django.core.exceptions import ValidationError


def validate_glb(value):
    """Check the GLB 2 header without reading the entire upload into memory."""
    position = value.tell()
    try:
        value.seek(0)
        header = value.read(12)
    finally:
        value.seek(position)
    if len(header) == 12:
        magic, version, length = unpack("<4sII", header)
        if magic == b"glTF" and version == 2 and length == value.size and length >= 20:
            return
    raise ValidationError("Upload a valid GLB 2.0 file.")
