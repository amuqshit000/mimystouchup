from django import forms
from django.conf import settings
from django.utils.functional import lazy
from django.utils.translation import get_language, gettext


def _photo_help() -> str:
    # Built when shown, so it follows the page language (fields are created at import time).
    from apps.core.money import localize_digits

    return gettext("Up to %(n)s photos, JPEG, PNG or WebP, 8 MB each.") % {
        "n": localize_digits(settings.PHOTO_MAX_PER_SUBMISSION, (get_language() or "en")[:2])}


photo_help = lazy(_photo_help, str)

ACCEPT_IMAGES = "image/jpeg,image/png,image/webp"


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiplePhotoField(forms.FileField):
    """Several photos in one input. Returns a list of uploaded files (possibly empty).
    Validation and sanitising happen in apps.workflow.photos."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": ACCEPT_IMAGES}))
        kwargs.setdefault("required", False)
        kwargs.setdefault("help_text", photo_help())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, list | tuple):
            return [single(d, initial) for d in data if d]
        return [single(data, initial)] if data else []
