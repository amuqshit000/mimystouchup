"""Published copy has separate English and Bangla fields (e.g. name_en / name_bn)."""

from django.db import models
from django.utils.translation import get_language


def current_language() -> str:
    lang = (get_language() or "en").split("-")[0]
    return "bn" if lang == "bn" else "en"


def translated(obj, field: str, language: str | None = None) -> str:
    """Return obj.<field>_<lang>, falling back to English when the Bangla copy is empty."""
    lang = language or current_language()
    value = getattr(obj, f"{field}_{lang}", "") or ""
    if not value and lang != "en":
        value = getattr(obj, f"{field}_en", "") or ""
    return value


class TranslatedModel(models.Model):
    """Adds obj.t('name') as a shortcut for translated(obj, 'name')."""

    class Meta:
        abstract = True

    def t(self, field: str) -> str:
        return translated(self, field)
