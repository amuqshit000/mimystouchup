"""Test settings: same PostgreSQL engine as development, fast hashing, in-memory mail."""

from .base import *  # noqa: F403
from .base import BASE_DIR

DEBUG = False
MIDDLEWARE = [m for m in MIDDLEWARE if m != "whitenoise.middleware.WhiteNoiseMiddleware"]  # noqa: F405
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "private": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
}
SITE_URL = "http://testserver"
MEDIA_ROOT = BASE_DIR / "var" / "test-media"
ACCOUNT_RATE_LIMITS = False
# The tests keep covering the (switched-off) Bangla version; test_english_only checks the
# default site.
BANGLA_ENABLED = True
LANGUAGES = [("en", "English"), ("bn", "Bangla")]
TAILWIND_CLI_AUTOMATIC_DOWNLOAD = False
# Tests never depend on the local .env integrations (e.g. a live bKash number set for the demo):
# they start from the simulated/disabled adapters, and individual tests override as needed.
INTEGRATIONS = {
    "PAYMENT_ADAPTER": "apps.integrations.payments.SimulatedBkashAdapter",
    "MODERATION_ADAPTER": "apps.integrations.moderation.HoldForReviewAdapter",
    "CHAT_REPLY_ADAPTER": "apps.integrations.chat.DisabledChatReplyAdapter",
}
BKASH_RECIPIENT_NUMBER = ""
BKASH_RECIPIENT_NAME = ""
