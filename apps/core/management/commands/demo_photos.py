"""Put the free demo photos (assets/demo, from Unsplash) on the demo services, portfolio, Ferry
products and the artist portrait, so the design can be judged with real-looking pictures.

    uv run manage.py demo_photos

Only for local development and design review: the photos are not Mimy's work or Ferry's
products (see assets/demo/CREDITS.md). Every alt text says "(demo photo)".
"""

from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from apps.beauty.models import GalleryItem, Service
from apps.core.models import Business
from apps.ferry.models import Product, ProductImage

DEMO = Path(settings.BASE_DIR) / "assets" / "demo"

SERVICES = {
    "bridal-makeup": ("service-bridal-makeup", "Bride in red and gold with soft glam makeup"),
    "reception-makeup": ("service-reception-makeup", "Bride in a red sari with evening makeup"),
    "holud-makeup": ("service-holud-makeup", "Holud look with a marigold flower crown"),
    "party-makeup": ("service-party-makeup", "Smiling guest with polished party makeup"),
    "bridal-henna": ("service-bridal-henna", "Bridal henna on both hands"),
    "guest-henna": ("service-guest-henna", "Simple floral henna on one hand"),
    "bridal-hairstyling": ("service-bridal-hairstyling", "Bridal bun with red roses"),
    "party-hairstyle": ("service-party-hairstyle", "Low bun with pink roses, seen from behind"),
}

# (file, title, service slug, alt). The first five are featured in the home slideshow.
GALLERY = [
    ("look-01", "Candlelit bridal portrait", "bridal-makeup",
     "Bride in a red veil smiling, lit by warm low light"),
    ("look-02", "Red and gold wedding look", "bridal-makeup",
     "Close-up of a bride in a red veil with a green and gold necklace"),
    ("look-03", "Soft rose reception glam", "reception-makeup",
     "Close-up of a bride with rose-toned eyeshadow and a nose ring"),
    ("look-04", "Twilight nikah look", "bridal-makeup",
     "Bride in a red dupatta with gold jewellery in soft violet light"),
    ("look-05", "Rose-crowned bridal hair", "bridal-hairstyling",
     "Bride with red roses pinned into a low bun"),
    ("look-06", "Sunlit holud glow", "holud-makeup",
     "Bride in a marigold crown resting her chin on her hand"),
    ("look-07", "Classic bridal glam", "bridal-makeup",
     "Bride in a red veil with a gold nose ring and necklace"),
    ("look-08", "Floral bridal mehndi", "bridal-henna",
     "Bride holding up a hand with detailed henna"),
    ("look-09", "Reception glamour", "reception-makeup",
     "Bride in an embroidered black and gold outfit touching her chin"),
    ("look-10", "Golden hour bride", "bridal-makeup",
     "Bride in a red veil with gold jewellery and soft smile"),
    ("look-11", "Pastel walima look", "reception-makeup",
     "Bride in a pale pink outfit with a gold crown"),
    ("look-12", "Gold and kohl", "bridal-makeup",
     "Close-up of bridal eye makeup and a gold maang tikka"),
    ("look-13", "Garden bride", "bridal-makeup",
     "Bride in a red sari seated outdoors against a dark wall"),
    ("look-14", "Holud in yellow and green", "holud-makeup",
     "Smiling bride in a green hijab and yellow outfit with flower jewellery"),
    ("look-15", "Bridal jewellery details", "reception-makeup",
     "Bride in pink with gold jewellery holding her dupatta"),
    ("look-16", "Red and gold nikah glam", "bridal-makeup",
     "Bride in a red sari with gold jewellery touching her earring"),
    ("look-17", "Soft-focus bridal portrait", "bridal-makeup",
     "Bride in a red veil with a gold maang tikka and henna on her hands"),
    ("look-18", "Veiled bride in gold", "bridal-makeup",
     "Bride lifting her red veil, wearing a gold nose ring and necklace"),
    ("look-19", "Mandap portrait", "bridal-makeup",
     "Bride in red and gold sitting in front of a decorated stage"),
    ("look-20", "Fuchsia reception look", "reception-makeup",
     "Bride in a fuchsia outfit and red veil with a gold nose ring"),
    ("look-21", "Window-light bride", "bridal-makeup",
     "Smiling bride in a red sari with a diamond necklace by a window"),
    ("look-22", "Maroon and silver bride", "reception-makeup",
     "Bride in a maroon and silver lehenga against a pale background"),
    ("look-23", "Kundan and soft glam", "bridal-makeup",
     "Bride with kundan jewellery and soft glam makeup, eyes lowered"),
    ("look-24", "Golden hour glam", "bridal-makeup",
     "Bride in a gold blouse and red veil against golden bokeh"),
    ("look-25", "Joyful bride", "bridal-makeup",
     "Laughing bride in maroon with gold kaleere and floral decorations"),
    ("look-26", "Bridal mehndi with bangles", "bridal-henna",
     "Henna-covered hands with red and gold bangles"),
    ("look-27", "Final touches", "bridal-makeup",
     "Makeup artist applying eyeshadow to a bride in a dimly lit room"),
    ("look-28", "Veil and blossoms", "bridal-makeup",
     "Smiling bride as her red veil is placed, with white flowers in front"),
    ("look-29", "Velvet evening look", "reception-makeup",
     "Bride in red covering one eye with her hand against dark curtains"),
    ("look-30", "Floral bridal crown", "bridal-hairstyling",
     "Bride in red with a crown of red and white flowers over her maang tikka"),
    ("look-31", "Roses and kundan", "bridal-hairstyling",
     "Bride with roses in her hair touching her kundan earring"),
    ("look-32", "Velvet red lehenga", "reception-makeup",
     "Bride in a deep red velvet lehenga against a red backdrop"),
    ("look-33", "Under the red veil", "bridal-makeup",
     "Bride under a red veil with a gold nose ring, eyes lowered"),
    ("look-34", "Mehndi and chooda", "bridal-henna",
     "Close-up of henna-covered hands with red bridal bangles"),
    ("look-35", "Marigold holud", "holud-makeup",
     "Smiling woman in a yellow sari beside strings of marigolds"),
    ("look-36", "Saffron holud glow", "holud-makeup",
     "Young woman in saffron and yellow with flower jewellery, eyes lowered"),
    ("look-37", "Mehndi in progress", "guest-henna",
     "Henna artist drawing a detailed pattern on a forearm"),
    ("look-38", "Holud blessings", "holud-makeup",
     "Laughing bride in yellow as family pour water over her at the holud"),
]

PRODUCTS = {
    "rongdhonu-silk-saree": [
        ("saree-1", "Woman in a pink and orange silk sari with gold jewellery"),
        ("saree-2", "Woman in a red and gold silk sari by the sea"),
        ("saree-3", "Woman in a purple and gold sari against a red wall"),
    ],
    "shiuli-cotton-kurti": [
        ("kurti-1", "Ivory cotton kurta set with pink floral print"),
        ("kurti-2", "Pink floral kurta and trousers"),
    ],
    "kantha-three-piece": [
        ("threepiece-1", "Woman in a printed three-piece smiling against a floral backdrop"),
        ("threepiece-2", "Woman in a red three-piece with a printed dupatta"),
    ],
    "made-to-measure-bridal-lehenga": [
        ("lehenga-1", "Bride in a red and gold lehenga holding her dupatta"),
        ("lehenga-2", "Bride in a red bridal lehenga with gold embroidery"),
    ],
}


def _file(name: str) -> File:
    path = DEMO / f"{name}.jpg"
    if not path.exists():
        raise CommandError(f"Missing {path}. The demo photos live in assets/demo.")
    return File(path.open("rb"), name=f"{name}.jpg")


def _put(field, name: str) -> None:
    """Store the demo photo on an image field, replacing (not duplicating) a previous copy."""
    if field and field.name:
        field.storage.delete(field.name)
    with _file(name) as f:
        field.save(f.name, f, save=False)


def _alt(text: str) -> str:
    return f"{text} (demo photo)"


class Command(BaseCommand):
    help = "Use the free demo photos in assets/demo for the demo content (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("demo_photos is for local development (DEBUG on) only.")
        with transaction.atomic():
            self.services()
            self.gallery()
            self.products()
            self.portrait()
        self.stdout.write(self.style.SUCCESS("Demo photos in place."))

    def services(self):
        for slug, (name, alt) in SERVICES.items():
            service = Service.objects.filter(slug=slug).first()
            if service is None:
                continue
            _put(service.image, name)
            service.image_alt_en, service.image_alt_bn = _alt(alt), ""
            service.save()

    def gallery(self):
        services = {s.slug: s for s in Service.objects.all()}
        keep = []
        for order, (name, title, slug, alt) in enumerate(GALLERY):
            service = services.get(slug)
            if service is None:
                continue
            item = GalleryItem.objects.filter(title_en=title).first() or GalleryItem(
                title_en=title)
            item.category, item.service = service.category, service
            item.alt_en, item.alt_bn = _alt(alt), ""
            item.is_published, item.is_featured, item.sort_order = True, order < 5, order
            _put(item.image, name)
            item.save()
            keep.append(item.pk)
        # Hide the old generated placeholders and demo photos that are no longer in the list.
        GalleryItem.objects.exclude(pk__in=keep).filter(
            Q(alt_en__icontains="placeholder") | Q(alt_en__icontains="(demo photo)")) \
            .update(is_published=False, is_featured=False)

    def products(self):
        for slug, photos in PRODUCTS.items():
            product = Product.objects.filter(slug=slug).first()
            if product is None:
                continue
            for old in product.images.all():
                if old.image:
                    old.image.storage.delete(old.image.name)
            product.images.all().delete()
            for order, (name, alt) in enumerate(photos):
                image = ProductImage(product=product, sort_order=order, alt_en=_alt(alt),
                                     alt_bn="")
                with _file(name) as f:
                    image.image.save(f.name, f, save=False)
                image.save()

    def portrait(self):
        touchup = Business.objects.filter(slug=Business.Slug.TOUCHUP).first()
        if touchup is None:
            return
        _put(touchup.portrait, "artist")
        touchup.portrait_alt_en = _alt("Makeup artist touching up a bride's face by a window")
        touchup.portrait_alt_bn = ""
        touchup.save()
