"""Search-engine basics: sitemap (both languages, with hreflang alternates), robots.txt and
schema.org data describing the business."""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

from apps.beauty.models import Service, TravelArea
from apps.ferry.models import Product

from .translation import translated

PROTOCOL = urlsplit(settings.SITE_URL).scheme or "https"

# Paths no search engine should crawl: private, staff and sign-in pages.
DISALLOW = ["/admin/", "/system-admin/", "/private/", "/lang/", "/i18n/",
            "/en/account/", "/bn/account/", "/en/auth/", "/bn/auth/",
            "/en/ferry/cart/", "/bn/ferry/cart/", "/en/ferry/requests/", "/bn/ferry/requests/",
            "/en/ferry/checkout/", "/bn/ferry/checkout/"]


class _Base(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    protocol = PROTOCOL


class StaticSitemap(_Base):
    changefreq = "weekly"
    PAGES = {"core:home": 1.0, "beauty:service_list": 0.9, "beauty:portfolio": 0.8,
             "beauty:availability": 0.8, "beauty:enquiry": 0.7, "core:about": 0.6,
             "core:contact": 0.6, "ferry:landing": 0.8, "ferry:policies": 0.4}

    def items(self):
        return list(self.PAGES)

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return self.PAGES[item]


class ServiceSitemap(_Base):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Service.objects.published().order_by("sort_order", "pk")

    def lastmod(self, obj):
        return obj.updated_at


class ProductSitemap(_Base):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Product.objects.listed().order_by("pk")


SITEMAPS = {"pages": StaticSitemap, "services": ServiceSitemap, "products": ProductSitemap}


@require_GET
@cache_page(60 * 60)
def robots_txt(request):
    lines = ["User-agent: *", *(f"Disallow: {path}" for path in DISALLOW), "",
             f"Sitemap: {settings.SITE_URL.rstrip('/')}{reverse('sitemap')}", ""]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def business_schema(business, language: str) -> dict:
    """schema.org BeautySalon for the home and contact pages. Only filled-in facts are listed,
    so placeholder details never reach search engines."""
    if business is None:
        return {}
    site = settings.SITE_URL.rstrip("/")
    data = {
        "@context": "https://schema.org",
        "@type": "BeautySalon",
        "name": translated(business, "name", language),
        "url": f"{site}/{language}/",
        "areaServed": [{"@type": "City", "name": translated(a, "name", language)}
                       for a in TravelArea.objects.filter(is_active=True)],
    }
    description = translated(business, "meta_description", language)
    if description:
        data["description"] = description
    if business.contact_phone:
        data["telephone"] = business.contact_phone
    if business.contact_email:
        data["email"] = business.contact_email
    address = translated(business, "address", language)
    if address:
        data["address"] = {"@type": "PostalAddress", "streetAddress": address,
                           "addressCountry": "BD"}
    if business.maps_url:
        data["hasMap"] = business.maps_url
    image = business.portrait or business.logo
    if image:
        data["image"] = f"{site}{image.url}"
    if business.logo:
        data["logo"] = f"{site}{business.logo.url}"
    same_as = [u for u in (business.facebook_url, business.instagram_url) if u]
    if same_as:
        data["sameAs"] = same_as
    return data
