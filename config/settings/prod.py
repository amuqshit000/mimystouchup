"""Public deployment (Docker Compose: Caddy -> Gunicorn, worker, PostgreSQL).
Requires HTTPS, persistent media volumes, a transactional email provider and the worker.
See deploy/README.md."""

from .base import *  # noqa: F403
from .base import MIDDLEWARE, env

DEBUG = False
SITE_URL = env("SITE_URL")  # required, e.g. https://mimystouchup.com

# Caddy terminates HTTPS and forwards X-Forwarded-Proto / X-Forwarded-For.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]  # container health check talks plain HTTP
TRUSTED_PROXY_COUNT = env.int("TRUSTED_PROXY_COUNT", default=1)
MIDDLEWARE = ["apps.core.middleware.ProxyClientIPMiddleware", *MIDDLEWARE]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
LANGUAGE_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=60 * 60 * 24 * 30)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[SITE_URL])

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# Server errors are emailed to these addresses (comma separated).
ADMINS = [("Owner", a) for a in env.list("DJANGO_ADMIN_EMAILS", default=[])]

# HSTS preload is deliberately off: joining the browsers' preload list is hard to undo, so it
# should be a conscious decision once the domain and all its subdomains are settled on HTTPS.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
