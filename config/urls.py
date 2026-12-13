from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.core.i18n_views import switch_language
from apps.core.ops import healthz, worker_health
from apps.core.seo import SITEMAPS, robots_txt

urlpatterns = [
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("healthz/", healthz, name="healthz"),
    path("healthz/worker/", worker_health, name="worker_health"),
    # Staff dashboard keeps the /admin path from the specification.
    path("admin/", include("apps.dashboard.urls")),
    # Django's built-in admin: owner and manager content editing until dashboard screens exist.
    path("system-admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("lang/<str:code>/", switch_language, name="switch_language"),
    # Customer uploads: served only after an ownership/staff check, never from MEDIA_URL.
    path("private/", include("apps.workflow.urls")),
]

urlpatterns += i18n_patterns(
    path("", include("apps.core.urls")),
    path("", include("apps.beauty.urls")),
    path("ferry/", include("apps.ferry.urls")),
    path("account/", include("apps.accounts.urls")),
    path("auth/", include("allauth.urls")),
    prefix_default_language=True,
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler500 = "apps.core.ops.server_error"
