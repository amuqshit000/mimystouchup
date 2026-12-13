"""Local development on Windows. Mail goes to Mailpit; nothing is sent to real services."""

from .base import *  # noqa: F403
from .base import BASE_DIR, env

DEBUG = env.bool("DJANGO_DEBUG", default=True)
INTERNAL_IPS = ["127.0.0.1"]

# runserver serves static files itself; WhiteNoise (and collectstatic) are for production.
MIDDLEWARE = [m for m in MIDDLEWARE if m != "whitenoise.middleware.WhiteNoiseMiddleware"]  # noqa: F405

# Plain static storage in development so templates work without collectstatic. URLs carry
# "?v=<modified time>" so browsers never keep an old stylesheet or script after a rebuild.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "apps.core.static_storage.VersionedStaticFilesStorage"},
    "private": PRIVATE_STORAGE,  # noqa: F405
}

# Fallback mail capture when Mailpit isn't running: EMAIL_BACKEND=...filebased.EmailBackend
EMAIL_FILE_PATH = BASE_DIR / "var" / "mail"
