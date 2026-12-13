from django.conf import settings
from django.utils.functional import SimpleLazyObject

from .models import Business
from .translation import current_language


def site(request):
    from apps.beauty.models import TravelArea

    businesses = {b.slug: b for b in Business.objects.filter(is_active=True)}
    touchup = businesses.get(Business.Slug.TOUCHUP)
    return {
        "site_url": settings.SITE_URL.rstrip("/"),
        # Default link-preview image: a featured portfolio photo, else the portrait.
        "share_image": SimpleLazyObject(lambda: _share_image(touchup)),
        "touchup": businesses.get(Business.Slug.TOUCHUP),
        "ferry_business": businesses.get(Business.Slug.FERRY),
        "travel_areas": TravelArea.objects.filter(is_active=True),
        "lang": current_language(),
        "multilingual": len(settings.LANGUAGES) > 1,
    }


def _share_image(touchup):
    from apps.beauty.models import GalleryItem

    item = GalleryItem.objects.published().filter(is_featured=True).first()
    if item and item.image:
        return item.image
    return touchup.portrait if touchup and touchup.portrait else None
