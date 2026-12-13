"""Public images (services, portfolio, products, portrait, logo).

Staff upload photos straight from a phone or camera, so every new upload is:

* turned upright (EXIF orientation) and stripped of all metadata, including GPS location,
  camera details and timestamps, by fully decoding and re-encoding it;
* limited to PUBLIC_MAX_SIDE pixels on its long side;
* given smaller WebP copies (VARIANT_WIDTHS) so phones download a fraction of the size.

Templates use {% responsive_img %} (core_tags), which lists the copies in a srcset.
"""

import io
import logging
from pathlib import PurePosixPath

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db.models.signals import post_save, pre_save
from PIL import Image, ImageOps, UnidentifiedImageError

log = logging.getLogger(__name__)

PUBLIC_MAX_SIDE = 2400
VARIANT_WIDTHS = (480, 960, 1600)
JPEG_QUALITY = 86
WEBP_QUALITY = 80

# model label -> image fields handled here
PUBLIC_IMAGE_FIELDS = {
    "beauty.Service": ("image",),
    "beauty.GalleryItem": ("image", "before_image"),
    "ferry.ProductImage": ("image",),
    "core.Business": ("portrait", "logo"),
}


def _has_alpha(img: Image.Image) -> bool:
    return img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)


def clean_image_bytes(data: bytes) -> tuple[bytes, str]:
    """Decode, rotate upright, drop metadata, cap the size and re-encode.
    Returns (bytes, extension). Transparent images (logos) stay PNG; photos become JPEG."""
    with Image.open(io.BytesIO(data)) as source:
        source.load()
        img = ImageOps.exif_transpose(source)
    alpha = _has_alpha(img)
    img = img.convert("RGBA" if alpha else "RGB")
    img.thumbnail((PUBLIC_MAX_SIDE, PUBLIC_MAX_SIDE), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    if alpha:
        img.save(out, "PNG", optimize=True)
        return out.getvalue(), "png"
    img.save(out, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    return out.getvalue(), "jpg"


def sanitize_upload(fieldfile) -> None:
    """Replace a not-yet-saved upload with its cleaned version (called before the model saves).
    Files that aren't readable images are left for the form validation to reject."""
    if not fieldfile or getattr(fieldfile, "_committed", True):
        return
    try:
        fieldfile.file.seek(0)
        data, ext = clean_image_bytes(fieldfile.file.read())
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        log.warning("Could not clean image %s: %s", fieldfile.name, exc)
        return
    name = f"{PurePosixPath(fieldfile.name).stem}.{ext}"
    fieldfile.file = ContentFile(data, name=name)
    fieldfile.name = name


def variant_name(name: str, width: int) -> str:
    path = PurePosixPath(name)
    return str(PurePosixPath("variants") / path.parent / f"{path.stem}-{width}.webp")


def original_width(name: str, storage=default_storage) -> int | None:
    key = f"img-width:{name}"
    width = cache.get(key)
    if width is None:
        try:
            with storage.open(name, "rb") as fh, Image.open(fh) as img:
                width = img.width
        except (OSError, UnidentifiedImageError, ValueError):
            return None
        cache.set(key, width, 60 * 60 * 24)
    return width


def build_variants(name: str, storage=default_storage, force: bool = False) -> list[int]:
    """Create the smaller WebP copies of a stored image. Returns the widths created."""
    if not name:
        return []
    try:
        with storage.open(name, "rb") as fh, Image.open(fh) as source:
            source.load()
            img = ImageOps.exif_transpose(source)
    except (OSError, UnidentifiedImageError, ValueError) as exc:
        log.warning("Could not build variants for %s: %s", name, exc)
        return []
    img = img.convert("RGBA" if _has_alpha(img) else "RGB")
    cache.set(f"img-width:{name}", img.width, 60 * 60 * 24)
    made = []
    for width in VARIANT_WIDTHS:
        if width >= img.width:
            break
        target = variant_name(name, width)
        if storage.exists(target):
            if not force:
                made.append(width)
                continue
            storage.delete(target)
        copy = img.copy()
        copy.thumbnail((width, width * 10), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        copy.save(out, "WEBP", quality=WEBP_QUALITY, method=6)
        storage.save(target, ContentFile(out.getvalue()))
        made.append(width)
    # A WebP at the original width too, so the largest choice in the srcset is not the (often
    # several times heavier) original JPEG.
    full = variant_name(name, img.width)
    if force and storage.exists(full):
        storage.delete(full)
    if not storage.exists(full):
        out = io.BytesIO()
        img.save(out, "WEBP", quality=WEBP_QUALITY, method=6)
        storage.save(full, ContentFile(out.getvalue()))
    made.append(img.width)
    return made


def srcset_for(fieldfile) -> str:
    """'url 480w, url 960w, original 2400w' for the copies that exist."""
    if not fieldfile:
        return ""
    storage = fieldfile.storage
    width = original_width(fieldfile.name, storage)
    if not width:
        return ""
    parts = [f"{storage.url(variant_name(fieldfile.name, w))} {w}w"
             for w in VARIANT_WIDTHS if w < width
             and storage.exists(variant_name(fieldfile.name, w))]
    full = variant_name(fieldfile.name, width)
    largest = storage.url(full) if storage.exists(full) else fieldfile.url
    parts.append(f"{largest} {width}w")
    return ", ".join(parts)


# --- signals ---------------------------------------------------------------------------------

def _clean_before_save(sender, instance, **kwargs):
    for field in PUBLIC_IMAGE_FIELDS.get(sender._meta.label, ()):
        sanitize_upload(getattr(instance, field))


def _variants_after_save(sender, instance, **kwargs):
    for field in PUBLIC_IMAGE_FIELDS.get(sender._meta.label, ()):
        fieldfile = getattr(instance, field)
        if fieldfile:
            build_variants(fieldfile.name, fieldfile.storage)


def connect_signals():
    from django.apps import apps

    for label in PUBLIC_IMAGE_FIELDS:
        model = apps.get_model(label)
        pre_save.connect(_clean_before_save, sender=model, dispatch_uid=f"clean-img-{label}")
        post_save.connect(_variants_after_save, sender=model,
                          dispatch_uid=f"variants-img-{label}")
