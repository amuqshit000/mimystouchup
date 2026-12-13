from django.conf import settings
from django.http import Http404
from django.shortcuts import render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop

from apps.beauty.models import GalleryItem, Service, TravelArea
from apps.ferry.models import Product
from apps.reviews.services import published_for

from .models import Business
from .seo import business_schema
from .translation import current_language


def _schema():
    return business_schema(Business.touchup(), current_language())


# The days of a Bangladeshi wedding, in order, with the service that suits each (home hero).
WEDDING_WEEK = [
    ("holud-makeup", gettext_noop("Gaye holud")),
    ("bridal-henna", gettext_noop("Mehedi")),
    ("bridal-makeup", gettext_noop("Biye")),
    ("reception-makeup", gettext_noop("Bou-bhat")),
]


def wedding_week(services):
    notes = {
        "holud-makeup": _("Fresh, glowing skin and a look bright enough for marigolds."),
        "bridal-henna": _("Bridal henna on both hands, the night before."),
        "bridal-makeup": _("The wedding look: long-wearing, made for daylight and flash."),
        "reception-makeup": _("An evening look for the reception."),
    }
    by_slug = {s.slug: s for s in services}
    days = []
    for slug, event in WEDDING_WEEK:
        service = by_slug.get(slug)
        if service is not None:
            days.append({"n": len(days) + 1, "event": _(event), "service": service,
                         "note": notes[slug]})
    return days


# The close-up for the home page's detail zoom story, and where its eyes, lips and skin are in
# that photo (x%, y%, zoom). Change these together when a real close-up replaces the demo one.
DETAIL_STORY_PHOTO = "Soft rose reception glam"
DETAIL_STORY_POINTS = {"eyes": ("46%", "26%", 2.4), "lips": ("35%", "42%", 2.6),
                       "skin": ("30%", "40%", 1.7)}


def home(request):
    services = list(Service.objects.published().order_by("sort_order"))
    return render(request, "core/home.html", {
        "services": services[:8],
        "week": wedding_week(services),
        "closeup": GalleryItem.objects.published().filter(title_en=DETAIL_STORY_PHOTO).first(),
        "points": DETAIL_STORY_POINTS,
        "hero_slides": (GalleryItem.objects.published().filter(is_featured=True)[:5]
                        or GalleryItem.objects.published()[:5]),
        "gallery": GalleryItem.objects.published()[:16],
        "ferry_products": Product.objects.listed().filter(is_featured=True)
        .prefetch_related("images")[:3],
        "travel_areas": TravelArea.objects.filter(is_active=True),
        "business_schema": _schema(),
        "reviews": published_for("touchup"),
    })


def about(request):
    return render(request, "core/about.html", {
        "travel_areas": TravelArea.objects.filter(is_active=True),
    })


def contact(request):
    return render(request, "core/contact.html", {
        "travel_areas": TravelArea.objects.filter(is_active=True),
        "business_schema": _schema(),
    })


def design_preview(request):
    """Local-only page showing card and photo style options side by side (DEBUG only)."""
    if not settings.DEBUG:
        raise Http404
    services = list(Service.objects.published().exclude(image="").order_by("sort_order")[:3])
    products = list(Product.objects.listed().prefetch_related("images")[:3])
    palettes = [
        ("sapphire", "Midnight sapphire and champagne",
         "Deep midnight blue with champagne gold. Timeless, luxurious, closest to today."),
        ("rosegold", "Navy and rose gold",
         "Navy with a soft rose-gold accent. Romantic and feminine, very bridal."),
        ("steel", "Steel blue and ice",
         "Cool blue-grey with an icy blue accent. The most modern and minimal."),
        ("velvet", "Indigo velvet and saffron",
         "Rich indigo with a saffron-gold accent. Warm and festive, with a hint of purple."),
    ]
    return render(request, "core/design_preview.html",
                  {"services": services, "products": products, "palettes": palettes})


def design_motion(request):
    """Local-only demos of motion and interaction features to choose from (DEBUG only)."""
    if not settings.DEBUG:
        raise Http404
    services = list(Service.objects.published().exclude(image="").order_by("sort_order")[:3])
    closeup = GalleryItem.objects.published().filter(title_en="Soft rose reception glam").first()
    product = Product.objects.listed().filter(slug="shiuli-cotton-kurti").prefetch_related(
        "images", "option_groups__values").first()
    return render(request, "core/design_motion.html", {
        "services": services, "closeup": closeup or GalleryItem.objects.published().first(),
        "product": product})

