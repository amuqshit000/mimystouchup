"""Customer photo pipeline: validate, sanitise, store privately, queue moderation.

Accepts JPEG, PNG and WebP (by decoded content, never by extension or browser-supplied type).
Each upload is fully decoded, checked for size and dimensions, rotated upright, stripped of all
metadata (EXIF incl. GPS, XMP, ICC, comments) by re-encoding the pixels only, scaled down to a
sensible maximum, and stored under a random name outside the public media folder.
"""

import hashlib
import io
import warnings
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


@dataclass(frozen=True)
class ProcessedPhoto:
    data: bytes
    extension: str
    content_type: str
    width: int
    height: int
    sha256: str


def process_upload(uploaded) -> ProcessedPhoto:
    if uploaded.size > settings.PHOTO_MAX_BYTES:
        raise ValidationError(_("Each photo must be 8 MB or smaller."), code="too_large")
    raw = uploaded.read()
    Image.MAX_IMAGE_PIXELS = settings.PHOTO_MAX_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            probe = Image.open(io.BytesIO(raw))
            fmt = probe.format
            probe.verify()  # structural check
            image = Image.open(io.BytesIO(raw))
            image.load()  # full decode
    except (UnidentifiedImageError, Image.DecompressionBombError,
            Image.DecompressionBombWarning, OSError, SyntaxError, ValueError):
        raise ValidationError(
            _("This file isn't a photo we can open. Please upload a JPEG, PNG or WebP image."),
            code="invalid") from None
    if fmt not in ALLOWED_FORMATS:
        raise ValidationError(_("Please upload a JPEG, PNG or WebP image."), code="format")
    if min(image.size) < settings.PHOTO_MIN_SIDE:
        raise ValidationError(_("This photo is too small. Please upload a larger image."),
                              code="too_small")

    if getattr(image, "n_frames", 1) > 1:
        image.seek(0)  # animated images: keep the first frame only
    image = ImageOps.exif_transpose(image)  # apply orientation before metadata is dropped
    has_alpha = image.mode in ("RGBA", "LA", "PA") or (
        image.mode == "P" and "transparency" in image.info)
    image = image.convert("RGBA" if has_alpha else "RGB")
    image.thumbnail((settings.PHOTO_MAX_LONG_SIDE, settings.PHOTO_MAX_LONG_SIDE),
                    Image.Resampling.LANCZOS)

    # Re-encode pixels only. A fresh image carries no EXIF/XMP/ICC/comments.
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    out = io.BytesIO()
    if has_alpha:
        clean.save(out, "PNG", optimize=True)
        ext, ctype = "png", "image/png"
    else:
        clean.save(out, "JPEG", quality=86, optimize=True, progressive=True)
        ext, ctype = "jpg", "image/jpeg"
    data = out.getvalue()
    return ProcessedPhoto(data=data, extension=ext, content_type=ctype, width=clean.width,
                          height=clean.height, sha256=hashlib.sha256(data).hexdigest())


def validate_uploads(files, limit: int | None = None) -> list[ProcessedPhoto]:
    limit = limit or settings.PHOTO_MAX_PER_SUBMISSION
    files = [f for f in files if f]
    if len(files) > limit:
        raise ValidationError(_("You can add up to %(n)d photos at a time.") % {"n": limit},
                              code="too_many")
    errors, processed = [], []
    for f in files:
        try:
            processed.append(process_upload(f))
        except ValidationError as exc:
            name = getattr(f, "name", "")
            errors.extend(f"{name}: {m}" if name else m for m in exc.messages)
    if errors:
        raise ValidationError(errors)
    return processed


def store_photo(*, request, processed: ProcessedPhoto, uploaded_by, purpose: str,
                message=None):
    """Save a processed photo and queue moderation. Call inside the business transaction."""
    from apps.jobs.queue import enqueue

    from .models import Photo

    photo = Photo(request=request, message=message, uploaded_by=uploaded_by, purpose=purpose,
                  extension=processed.extension, content_type=processed.content_type,
                  width=processed.width, height=processed.height,
                  size_bytes=len(processed.data), sha256=processed.sha256)
    photo.file.save(f"{photo.uuid.hex}.{processed.extension}", ContentFile(processed.data),
                    save=False)
    photo.save()
    enqueue("moderate_photo", {"photo_id": photo.pk}, dedupe_key=f"moderate-photo:{photo.pk}")
    return photo
