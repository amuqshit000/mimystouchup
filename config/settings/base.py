"""Settings shared by every environment. Environment-specific files import from here."""

from pathlib import Path

import environ
from csp.constants import NONE, SELF
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parents[2]

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env", overwrite=False)

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.postgres",
    "django.contrib.sitemaps",
    "apps.core.admin_apps.SystemAdminConfig",
    "allauth",
    "allauth.account",
    "phonenumber_field",
    "django_htmx",
    "django_tailwind_cli",
    "csp",
    "apps.core",
    "apps.accounts",
    "apps.audit",
    "apps.integrations",
    "apps.jobs",
    "apps.notifications",
    "apps.workflow",
    "apps.billing",
    "apps.beauty",
    "apps.ferry",
    "apps.payments",
    "apps.assistant",
    "apps.reviews",
    "apps.promotions",
    "apps.expenses",
    "apps.dashboard",
]

MIDDLEWARE = [
    "apps.core.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "csp.middleware.CSPMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site",
                "apps.workflow.context_processors.chat",
                "apps.ferry.context_processors.cart",
                "apps.payments.context_processors.pending_payments",
                "apps.reviews.context_processors.pending_reviews",
            ],
        },
    },
]

# --- Database -------------------------------------------------------------------------------
# PostgreSQL only: the booking rules rely on range types and exclusion constraints.
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["ATOMIC_REQUESTS"] = False
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DATABASE_CONN_MAX_AGE", default=60)
DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 5
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Accounts -------------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "account:overview"
ACCOUNT_LOGOUT_REDIRECT_URL = "core:home"

ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_SIGNUP_FORM_CLASS = "apps.accounts.forms.SignupDetailsForm"
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_CONFIRM_EMAIL_ON_GET = False
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE = False
ACCOUNT_SESSION_REMEMBER = None
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[Mimy's Touchup] "
ACCOUNT_ADAPTER = "apps.accounts.adapters.AccountAdapter"
# allauth's built-in rate limits (login failures, signup, password reset, confirmation emails).
ACCOUNT_RATE_LIMITS = {
    "login_failed": "10/m/ip,5/5m/key",
    "signup": "20/m/ip",
    "reset_password": "20/m/ip,5/m/key",
    "confirm_email": "1/3m/key",
}

PHONENUMBER_DEFAULT_REGION = "BD"
PHONENUMBER_DEFAULT_FORMAT = "INTERNATIONAL"

# --- Language, time and money ---------------------------------------------------------------
LANGUAGE_CODE = "en"
# The Bangla version is built and translated but switched off until the owner wants it:
# BANGLA_ENABLED=true brings back /bn/ pages, the language switchers and Bangla emails.
BANGLA_ENABLED = env.bool("BANGLA_ENABLED", default=False)
LANGUAGES = [("en", _("English"))] + ([("bn", _("Bangla"))] if BANGLA_ENABLED else [])
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_I18N = True
USE_TZ = True  # stored in UTC
TIME_ZONE = "Asia/Dhaka"  # appointment dates and reporting periods are interpreted here
LANGUAGE_COOKIE_NAME = "mt_language"
LANGUAGE_COOKIE_SAMESITE = "Lax"

# --- Static and media -----------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", default=str(BASE_DIR / "var" / "media")))
# Customer uploads (chat photos, inspiration images) go here, never under MEDIA_ROOT.
PRIVATE_MEDIA_ROOT = Path(env("PRIVATE_MEDIA_ROOT", default=str(BASE_DIR / "var" / "private")))
PRIVATE_STORAGE = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": PRIVATE_MEDIA_ROOT, "base_url": None},
}
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    "private": PRIVATE_STORAGE,
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# --- Customer photo uploads (chat, inspiration, reference) ----------------------------------
PHOTO_MAX_BYTES = 8 * 1024 * 1024
PHOTO_MAX_PER_SUBMISSION = 4
PHOTO_MAX_PIXELS = 40_000_000  # decompression-bomb guard (e.g. 8000 x 5000)
PHOTO_MIN_SIDE = 64
PHOTO_MAX_LONG_SIDE = 2560  # re-encoded copies are scaled down to this
PHOTO_UPLOADS_PER_HOUR = 30
CHAT_MESSAGES_PER_MINUTE = 20

# --- Workflow --------------------------------------------------------------------------------
# Absolute base for links in emails (no trailing slash).
SITE_URL = env("SITE_URL", default="http://localhost:8000")
CHAT_POLL_SECONDS = 5
CHAT_EMAIL_COALESCE_MINUTES = 30

TAILWIND_CLI_PATH = BASE_DIR / ".local" / "bin"
TAILWIND_CLI_VERSION = env("TAILWIND_CLI_VERSION", default="4.3.5")
TAILWIND_CLI_SRC_CSS = "assets/css/source.css"
TAILWIND_CLI_DIST_CSS = "css/site.css"

# --- Email ----------------------------------------------------------------------------------
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=1025)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Mimy's Touchup <hello@mimystouchup.test>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_TIMEOUT = 10

# --- Cache (used by allauth rate limits) ----------------------------------------------------
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# --- Security -------------------------------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [SELF],
        "style-src": [SELF],
        "img-src": [SELF, "data:"],
        "font-src": [SELF],
        "connect-src": [SELF],
        "form-action": [SELF],
        "frame-ancestors": [NONE],
        "base-uri": [SELF],
        "object-src": [NONE],
    },
}

# --- Integrations (all swappable; none need credentials for the local demo) ------------------
INTEGRATIONS = {
    "PAYMENT_ADAPTER": env(
        "PAYMENT_ADAPTER", default="apps.integrations.payments.SimulatedBkashAdapter"),
    "MODERATION_ADAPTER": env(
        "MODERATION_ADAPTER", default="apps.integrations.moderation.HoldForReviewAdapter"),
    "CHAT_REPLY_ADAPTER": env(
        "CHAT_REPLY_ADAPTER", default="apps.integrations.chat.DisabledChatReplyAdapter"),
}
BKASH_RECIPIENT_NUMBER = env("BKASH_RECIPIENT_NUMBER", default="")
BKASH_RECIPIENT_NAME = env("BKASH_RECIPIENT_NAME", default="")
OLLAMA_URL = env("OLLAMA_URL", default="http://127.0.0.1:11434")
OLLAMA_MODEL = env("OLLAMA_MODEL", default="")

# Every line carries the request ID (also sent as X-Request-ID and shown on the error page).
# In production, errors from the app and the background worker (a job or email that failed for
# good) are also emailed to ADMINS (DJANGO_ADMIN_EMAILS), like Django's own server errors.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.core.middleware.RequestIDLogFilter"},
        "require_debug_false": {"()": "django.utils.log.RequireDebugFalse"},
    },
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "filters": ["request_id"],
                    "formatter": "plain"},
        "mail_admins": {"class": "django.utils.log.AdminEmailHandler", "level": "ERROR",
                        "filters": ["require_debug_false"]},
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
    "loggers": {
        "apps": {"handlers": ["mail_admins"], "level": "INFO"},
    },
}

# Link fields in forms assume https:// when no scheme is typed (Django 6 default).
FORMS_URLFIELD_ASSUME_HTTPS = True
