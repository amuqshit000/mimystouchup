"""Fictional demo data for local development. Safe to run repeatedly.

    uv run manage.py seed_demo

Creates both businesses, services, portfolio items, Ferry products with options, a few calendar
blocks, four demo accounts and published demo reviews (from fictional @example.test reviewers,
each on a completed demo booking or order, which launch_check flags before going live).
Demo passwords come from DEMO_PASSWORD in .env. Images are generated placeholders, never real
photos. Prices are illustrative until the owner confirms them.
"""

import io
import math
import os
from datetime import datetime, time, timedelta

from allauth.account.models import EmailAddress
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFilter

from apps.accounts.models import Role, User
from apps.beauty.models import Artist, GalleryItem, Reservation, Service, TravelArea
from apps.core.models import Business
from apps.core.money import taka_to_paisa
from apps.ferry.models import MeasurementField, OptionGroup, OptionValue, Product, ProductImage

TOUCHUP_PALETTE = [("#f3e3dc", "#c99aa7"), ("#efe2d0", "#b89566"), ("#f6e9e4", "#9e5b6f"),
                   ("#ece0e6", "#8e6a85"), ("#f1e6da", "#c08e74")]
FERRY_PALETTE = [("#ffd59a", "#c2185b"), ("#ffe3b0", "#0e7a6f"), ("#ffc7d9", "#e89a00"),
                 ("#ffe8c2", "#7b2a8c")]


def placeholder_image(seed: int, size=(900, 1125), palette=TOUCHUP_PALETTE) -> ContentFile:
    """Soft abstract gradient used instead of real photos in the demo."""
    top, bottom = palette[seed % len(palette)]
    w, h = size
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    t_rgb = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5))
    b_rgb = tuple(int(bottom[i:i + 2], 16) for i in (1, 3, 5))
    for y in range(h):
        k = y / h
        draw.line([(0, y), (w, y)], fill=tuple(int(t_rgb[i] + (b_rgb[i] - t_rgb[i]) * k)
                                               for i in range(3)))
    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for i in range(4):
        angle = seed * 1.7 + i * 1.3
        cx = w / 2 + math.cos(angle) * w * 0.28
        cy = h / 2 + math.sin(angle) * h * 0.22
        r = w * (0.18 + 0.06 * ((seed + i) % 3))
        od.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 46))
    overlay = overlay.filter(ImageFilter.GaussianBlur(30))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
    return ContentFile(buf.getvalue())


SERVICES = [
    # slug, category, en, bn, summary en, summary bn, taka, minutes, travel
    ("bridal-makeup", "makeup", "Bridal makeup", "ব্রাইডাল মেকআপ",
     "Full bridal look for your wedding day, designed around your outfit and skin.",
     "আপনার পোশাক ও ত্বকের সাথে মিলিয়ে বিয়ের দিনের পূর্ণ ব্রাইডাল লুক।", 12000, 150, True),
    ("reception-makeup", "makeup", "Reception makeup", "রিসেপশন মেকআপ",
     "An elegant evening look that lasts through photos and dancing.",
     "ছবি আর অনুষ্ঠানের পুরো সময় টিকে থাকা মার্জিত সন্ধ্যার লুক।", 9000, 120, True),
    ("holud-makeup", "makeup", "Holud makeup", "হলুদ মেকআপ",
     "Fresh, glowing makeup made for a joyful gaye holud.",
     "আনন্দময় গায়ে হলুদের জন্য সতেজ, উজ্জ্বল মেকআপ।", 6000, 90, True),
    ("party-makeup", "makeup", "Party and guest makeup", "পার্টি ও অতিথি মেকআপ",
     "Polished makeup for guests, family and special occasions.",
     "অতিথি, পরিবার ও বিশেষ অনুষ্ঠানের জন্য পরিপাটি মেকআপ।", 3000, 60, True),
    ("bridal-henna", "henna", "Bridal henna", "ব্রাইডাল মেহেদি",
     "Detailed bridal mehndi for hands and feet in traditional or modern designs.",
     "ঐতিহ্যবাহী বা আধুনিক নকশায় হাত ও পায়ের বিস্তারিত ব্রাইডাল মেহেদি।", 4000, 180, True),
    ("guest-henna", "henna", "Guest henna", "অতিথিদের মেহেদি",
     "Simple, pretty designs for family and friends. Priced per person.",
     "পরিবার ও বন্ধুদের জন্য সহজ, সুন্দর নকশা। প্রতিজনের মূল্য।", 800, 30, True),
    ("bridal-hairstyling", "hair", "Bridal hairstyling", "ব্রাইডাল হেয়ারস্টাইল",
     "Buns, braids and soft waves, secured for a long day with dupatta setting.",
     "খোঁপা, বেণি বা নরম ঢেউ, দোপাট্টা সেটিংসহ সারাদিন টিকে থাকার মতো।", 3500, 60, True),
    ("party-hairstyle", "hair", "Party hairstyle", "পার্টি হেয়ারস্টাইল",
     "Quick, elegant styling for guests and events.",
     "অতিথি ও অনুষ্ঠানের জন্য দ্রুত, মার্জিত স্টাইলিং।", 1500, 40, False),
]

INCLUDES = {
    "en": "Skin preparation\nLong-wear base and setting\nLashes\nTouch-up kit for the day",
    "bn": "ত্বকের প্রস্তুতি\nদীর্ঘস্থায়ী বেস ও সেটিং\nল্যাশ\nসারাদিনের টাচ-আপ কিট",
}


class Command(BaseCommand):
    help = "Create or refresh fictional demo data for local development."

    def add_arguments(self, parser):
        parser.add_argument("--allow-production", action="store_true",
                            help="Seed even though DEBUG is off (never on the live site)")

    def handle(self, *args, allow_production=False, **options):
        from django.conf import settings

        if not settings.DEBUG and not allow_production:
            raise CommandError("seed_demo adds fake accounts and bookings, so it only runs "
                               "with DEBUG on. Use setup_site for a real site.")
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            raise CommandError("Set DEMO_PASSWORD in .env before seeding demo accounts.")
        with transaction.atomic():
            self.businesses()
            artist = self.people(password)
            self.travel_areas()
            services = self.services()
            self.gallery(services)
            self.products()
            self.delivery_zones()
            self.calendar(artist)
            self.promotions()
            self.reviews()
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Demo accounts (password = DEMO_PASSWORD from .env):")
        for email, role in DEMO_USERS:
            self.stdout.write(f"  {role:<9} {email}")

    def promotions(self):
        from apps.promotions.models import DiscountCode

        owner = User.objects.filter(role=Role.OWNER).order_by("pk").first()
        DiscountCode.objects.get_or_create(code="DEMO10", defaults={
            "description": "[demo] 10% off for testing checkout", "kind": "percent",
            "percent": 10, "max_discount_paisa": 50_000, "created_by": owner})

    # --- reviews ------------------------------------------------------------------------
    def reviews(self):
        """Published reviews from fictional customers, so the review carousels can be seen.
        Each sits on its own completed demo request, as real reviews must."""
        from apps.beauty.models import BeautyEnquiry
        from apps.ferry.models import FerryRequest
        from apps.reviews.models import Review
        from apps.workflow.models import RequestKind, RequestStatus, WorkRequest
        from apps.workflow.services import REFERENCE_PREFIX, next_reference

        owner = User.objects.filter(role=Role.OWNER).order_by("pk").first()
        today = timezone.localdate()
        for n, (brand, name, shown, rating, body, reply) in enumerate(DEMO_REVIEWS, start=1):
            email = f"reviewer.{n}@example.test"
            user, created = User.objects.get_or_create(email=email, defaults={
                "full_name": name, "role": Role.CUSTOMER})
            if created:
                user.set_unusable_password()
                user.save()
            if Review.objects.filter(customer=user).exists():
                continue
            business = Business.objects.get(slug=brand)
            kind = RequestKind.BEAUTY if brand == Business.Slug.TOUCHUP else RequestKind.FERRY
            request = WorkRequest.objects.create(
                reference=next_reference(REFERENCE_PREFIX[kind]), kind=kind, business=business,
                customer=user, status=RequestStatus.COMPLETED)
            if kind == RequestKind.BEAUTY:
                BeautyEnquiry.objects.create(
                    request=request, event_date=today - timedelta(days=20 + n * 9),
                    preferred_start=time(9), location="studio", contact_phone="01700000000")
            else:
                FerryRequest.objects.create(
                    request=request, channel=FerryRequest.Channel.WEBSITE,
                    subtotal_paisa=taka_to_paisa(4500), total_paisa=taka_to_paisa(4500))
            published = timezone.now() - timedelta(days=n * 6)
            Review.objects.create(
                business=business, request=request, customer=user, rating=rating, body=body,
                display_name=shown, status=Review.Status.PUBLISHED, reply=reply,
                moderated_at=published, moderated_by=owner, published_at=published)

    # --- brands and people --------------------------------------------------------------
    def businesses(self):
        Business.objects.update_or_create(slug=Business.Slug.TOUCHUP, defaults={
            "name_en": "Mimy's Touchup", "name_bn": "মিমি'স টাচআপ",
            "tagline_en": "Bridal makeup, henna and hairstyling",
            "tagline_bn": "ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইল",
            "contact_email": "hello@mimystouchup.test",
            "address_en": "Studio address to be confirmed, Mymensingh",
            "address_bn": "স্টুডিওর ঠিকানা শীঘ্রই জানানো হবে, ময়মনসিংহ",
        })
        Business.objects.update_or_create(slug=Business.Slug.FERRY, defaults={
            "name_en": "Ferry", "name_bn": "ফেরি",
            "tagline_en": "Sarees, kurtis and women's outfits",
            "tagline_bn": "শাড়ি, কুর্তি ও মেয়েদের পোশাক",
            "contact_email": "ferry@mimystouchup.test",
            "checkout_enabled": True, "cod_advance_percent": 30,
            "policies_en": "[demo] Placeholder policy for local testing only. Replace it with "
                           "Ferry's real return, exchange and cancellation terms before going "
                           "live.\n\n[demo] Ready-stock items can be exchanged within 3 days "
                           "of delivery if unworn, with tags. Made-to-measure pieces can't be "
                           "returned once cutting has started.",
            "policies_bn": "[ডেমো] শুধু পরীক্ষার জন্য একটি নমুনা নীতি। চালু করার আগে ফেরির আসল "
                           "ফেরত, বদল ও বাতিলের শর্ত দিয়ে এটি বদলে দিন।\n\n[ডেমো] রেডি স্টকের "
                           "পণ্য ডেলিভারির ৩ দিনের মধ্যে, না পরা অবস্থায় ট্যাগসহ বদলানো যাবে। "
                           "মাপমতো পোশাক কাটা শুরু হলে ফেরত নেওয়া যাবে না।",
        })

    def people(self, password):
        users = {}
        for email, role in DEMO_USERS:
            user, created = User.objects.get_or_create(email=email, defaults={
                "full_name": DEMO_NAMES[email], "role": role})
            if created or not user.check_password(password):
                user.set_password(password)
            user.role = role
            user.full_name = DEMO_NAMES[email]
            user.save()
            EmailAddress.objects.update_or_create(
                user=user, email=email, defaults={"verified": True, "primary": True})
            users[email] = user
        artist, _ = Artist.objects.get_or_create(
            is_default=True, defaults={"display_name": "Mimy"})
        artist.user = users["mimy@mimystouchup.test"]
        artist.save()
        return artist

    def travel_areas(self):
        for order, (en, bn) in enumerate([("Mymensingh city", "ময়মনসিংহ শহর"), ("Nakla", "নকলা"),
                                          ("Sherpur city", "শেরপুর শহর")]):
            TravelArea.objects.update_or_create(
                name_en=en, defaults={"name_bn": bn, "sort_order": order, "is_active": True})

    # --- beauty -------------------------------------------------------------------------
    def services(self):
        services = {}
        for order, (slug, cat, en, bn, sen, sbn, taka, minutes, travel) in enumerate(SERVICES):
            service, created = Service.objects.update_or_create(slug=slug, defaults={
                "category": cat, "name_en": en, "name_bn": bn,
                "summary_en": sen, "summary_bn": sbn,
                "description_en": sen + "\n\nEvery booking starts with a short consultation so "
                "your look suits your outfit, skin and the light at your venue.",
                "description_bn": sbn + "\n\nপ্রতিটি বুকিং শুরু হয় একটি ছোট পরামর্শ দিয়ে, যাতে "
                "আপনার লুক পোশাক, ত্বক ও অনুষ্ঠানের আলোর সাথে মানানসই হয়।",
                "includes_en": INCLUDES["en"] if cat == "makeup" else "",
                "includes_bn": INCLUDES["bn"] if cat == "makeup" else "",
                "starting_price_paisa": taka_to_paisa(taka),
                "typical_duration_minutes": minutes,
                "offers_studio": True, "offers_travel": travel,
                "image_alt_en": f"Placeholder image for {en.lower()} (demo)",
                "image_alt_bn": f"{bn}-এর জন্য নমুনা ছবি (ডেমো)",
                "is_published": True, "sort_order": order,
            })
            if not service.image:
                service.image.save(f"{slug}.jpg", placeholder_image(order, (1200, 900)))
            services[slug] = service
        return services

    def gallery(self, services):
        items = [
            ("bridal-makeup", "Red and gold wedding look", "লাল-সোনালি বিয়ের লুক"),
            ("reception-makeup", "Soft rose reception glam", "কোমল গোলাপি রিসেপশন লুক"),
            ("holud-makeup", "Sunlit holud glow", "রোদেলা হলুদ লুক"),
            ("bridal-henna", "Floral bridal mehndi", "ফুলেল ব্রাইডাল মেহেদি"),
            ("bridal-hairstyling", "Braided bridal bun", "বেণি করা ব্রাইডাল খোঁপা"),
            ("party-makeup", "Evening guest makeup", "সন্ধ্যার অতিথি মেকআপ"),
            ("guest-henna", "Minimal guest henna", "সাধারণ অতিথি মেহেদি"),
            ("bridal-makeup", "Classic nikah look", "ক্লাসিক আকদ লুক"),
            ("party-hairstyle", "Soft waves for a reception", "রিসেপশনের জন্য নরম ঢেউ"),
        ]
        for order, (slug, en, bn) in enumerate(items):
            service = services[slug]
            item, _ = GalleryItem.objects.update_or_create(title_en=en, defaults={
                "title_bn": bn, "category": service.category, "service": service,
                "alt_en": f"Placeholder for portfolio photo: {en.lower()} (demo image)",
                "alt_bn": f"পোর্টফোলিও ছবির নমুনা: {bn} (ডেমো)",
                "is_published": True, "is_featured": order < 6, "sort_order": order,
            })
            if not item.image:
                item.image.save(f"portfolio-{order + 1}.jpg", placeholder_image(order + 3))

    def delivery_zones(self):
        """Placeholder fees until the owner confirms them (CONTENT_AND_DECISIONS.md 6.4)."""
        from apps.ferry.models import DeliveryZone

        for order, (en, bn, taka, note_en, note_bn) in enumerate([
            ("Mymensingh city", "ময়মনসিংহ শহর", 60, "Usually 1–2 days", "সাধারণত ১–২ দিন"),
            ("Mymensingh division", "ময়মনসিংহ বিভাগ", 100, "Usually 2–3 days",
             "সাধারণত ২–৩ দিন"),
            ("Dhaka", "ঢাকা", 120, "Usually 2–3 days", "সাধারণত ২–৩ দিন"),
            ("Rest of Bangladesh", "বাংলাদেশের অন্যান্য এলাকা", 150, "Usually 3–5 days",
             "সাধারণত ৩–৫ দিন"),
        ]):
            DeliveryZone.objects.update_or_create(name_en=en, defaults={
                "name_bn": bn, "fee_paisa": taka_to_paisa(taka), "note_en": note_en,
                "note_bn": note_bn, "sort_order": order, "is_active": True})

    def calendar(self, artist):
        """A few demo blocks relative to today, in Asia/Dhaka local time."""
        Reservation.objects.filter(private_note__startswith="[demo]").delete()
        tz = timezone.get_default_timezone()
        today = timezone.localdate()

        def at(days, hour):
            return timezone.make_aware(datetime.combine(today + timedelta(days=days),
                                                        time(hour)), tz)

        def full_day(days):
            return (at(days, 0), at(days + 1, 0))

        blocks = [
            (full_day(9), "[demo] Family event"),
            ((at(15, 14), at(15, 20)), "[demo] Booked afternoon"),
            (full_day(23), "[demo] Away"),
            (full_day(24), "[demo] Away"),
        ]
        for during, note in blocks:
            Reservation.objects.create(artist=artist, kind=Reservation.Kind.BLOCK,
                                       during=during, private_note=note)

    # --- Ferry --------------------------------------------------------------------------
    def products(self):
        specs = [
            {
                "slug": "rongdhonu-silk-saree", "category": "saree", "availability": "ready",
                "name_en": "Rongdhonu silk saree", "name_bn": "রংধনু সিল্ক শাড়ি",
                "summary_en": "Lightweight silk with a woven rainbow border.",
                "summary_bn": "রংধনু রঙের বোনা পাড়সহ হালকা সিল্ক।",
                "taka": 4800, "starting": False,
                "lead_en": "Ships in 2–3 days", "lead_bn": "২–৩ দিনের মধ্যে পাঠানো হয়",
                "note_en": "Limited pieces in each colour", "note_bn": "প্রতিটি রঙে সীমিত সংখ্যক",
                "options": [
                    ("colour", "Colour", "রং", [("Crimson", "লাল", 0), ("Emerald", "পান্না সবুজ", 0),
                                                ("Saffron", "জাফরান", 0)]),
                    ("stitching", "Blouse", "ব্লাউজ", [("Unstitched piece", "সেলাই ছাড়া", 0),
                                                       ("Stitched to size", "মাপমতো সেলাই", 600)]),
                ],
            },
            {
                "slug": "shiuli-cotton-kurti", "category": "kurti", "availability": "ready",
                "name_en": "Shiuli cotton kurti", "name_bn": "শিউলি কটন কুর্তি",
                "summary_en": "Breathable everyday cotton with hand-block shiuli flowers.",
                "summary_bn": "হাতে ছাপা শিউলি ফুলের নকশায় আরামদায়ক কটন।",
                "taka": 1650, "starting": False,
                "lead_en": "Ships in 2–3 days", "lead_bn": "২–৩ দিনের মধ্যে পাঠানো হয়",
                "note_en": "", "note_bn": "",
                "options": [
                    ("size", "Size", "সাইজ", [("S", "S", 0), ("M", "M", 0), ("L", "L", 0),
                                              ("XL", "XL", 100)]),
                    ("colour", "Colour", "রং", [("Ivory", "আইভরি", 0), ("Mint", "মিন্ট", 0)]),
                ],
            },
            {
                "slug": "kantha-three-piece", "category": "outfit", "availability": "preorder",
                "name_en": "Kantha three-piece", "name_bn": "কাঁথা থ্রি-পিস",
                "summary_en": "Kameez, salwar and dupatta with kantha stitch detailing.",
                "summary_bn": "কাঁথা ফোঁড়ের কাজসহ কামিজ, সালোয়ার ও ওড়না।",
                "taka": 3200, "starting": False,
                "lead_en": "Preorder: ships in 7–10 days",
                "lead_bn": "প্রি-অর্ডার: ৭–১০ দিনের মধ্যে পাঠানো হয়",
                "note_en": "Made in small batches", "note_bn": "অল্প পরিমাণে তৈরি করা হয়",
                "options": [
                    ("size", "Size", "সাইজ", [("S", "S", 0), ("M", "M", 0), ("L", "L", 0)]),
                    ("fabric", "Fabric", "কাপড়", [("Cotton", "কটন", 0), ("Linen", "লিনেন", 400)]),
                ],
            },
            {
                "slug": "made-to-measure-bridal-lehenga", "category": "outfit",
                "availability": "custom",
                "name_en": "Made-to-measure bridal lehenga",
                "name_bn": "মাপমতো ব্রাইডাল লেহেঙ্গা",
                "summary_en": "Designed with you, stitched to your measurements.",
                "summary_bn": "আপনার সাথে মিলে নকশা, আপনার মাপে সেলাই।",
                "taka": 18000, "starting": True,
                "lead_en": "3–4 weeks after quote acceptance",
                "lead_bn": "কোটেশন গ্রহণের পর ৩–৪ সপ্তাহ",
                "note_en": "Final price confirmed in your quote",
                "note_bn": "চূড়ান্ত মূল্য কোটেশনে নিশ্চিত করা হবে",
                "options": [
                    ("fabric", "Fabric", "কাপড়", [("Silk", "সিল্ক", 0),
                                                   ("Velvet", "ভেলভেট", 3000)]),
                ],
                "measurements": [("Bust", "বুক"), ("Waist", "কোমর"), ("Hip", "নিতম্ব"),
                                 ("Length", "দৈর্ঘ্য")],
            },
        ]
        for order, spec in enumerate(specs):
            product, _ = Product.objects.update_or_create(slug=spec["slug"], defaults={
                "category": spec["category"], "availability": spec["availability"],
                "name_en": spec["name_en"], "name_bn": spec["name_bn"],
                "summary_en": spec["summary_en"], "summary_bn": spec["summary_bn"],
                "description_en": spec["summary_en"] + "\n\nColours may look slightly "
                "different on screen. Care: gentle hand wash or dry clean.",
                "description_bn": spec["summary_bn"] + "\n\nস্ক্রিনে রং সামান্য ভিন্ন দেখাতে পারে। "
                "যত্ন: হালকা হাতে ধোয়া বা ড্রাই ক্লিন।",
                "base_price_paisa": taka_to_paisa(spec["taka"]),
                "price_is_starting": spec["starting"],
                "lead_time_en": spec["lead_en"], "lead_time_bn": spec["lead_bn"],
                "availability_note_en": spec["note_en"], "availability_note_bn": spec["note_bn"],
                "requires_measurements": bool(spec.get("measurements")),
                "is_listed": True, "is_featured": order < 3, "sort_order": order,
            })
            if not product.images.exists():
                for i in range(2):
                    img = ProductImage(product=product, sort_order=i,
                                       alt_en=f"Placeholder for {spec['name_en']} photo "
                                              f"{i + 1} (demo image)",
                                       alt_bn=f"{spec['name_bn']}-এর নমুনা ছবি {i + 1} (ডেমো)")
                    img.image.save(f"{spec['slug']}-{i + 1}.jpg",
                                   placeholder_image(order * 2 + i, (900, 1200), FERRY_PALETTE),
                                   save=False)
                    img.save()
            for g_order, (kind, gen, gbn, values) in enumerate(spec["options"]):
                group, _ = OptionGroup.objects.update_or_create(
                    product=product, kind=kind,
                    defaults={"name_en": gen, "name_bn": gbn, "sort_order": g_order})
                for v_order, (ven, vbn, delta) in enumerate(values):
                    OptionValue.objects.update_or_create(group=group, label_en=ven, defaults={
                        "label_bn": vbn, "price_delta_paisa": taka_to_paisa(delta),
                        "sort_order": v_order})
            for m_order, (men, mbn) in enumerate(spec.get("measurements", [])):
                MeasurementField.objects.update_or_create(product=product, label_en=men, defaults={
                    "label_bn": mbn, "unit": MeasurementField.Unit.INCH, "sort_order": m_order})


DEMO_USERS = [
    ("owner@mimystouchup.test", Role.OWNER),
    ("mimy@mimystouchup.test", Role.MANAGER),
    ("customer.one@example.test", Role.CUSTOMER),
    ("customer.two@example.test", Role.CUSTOMER),
]
DEMO_NAMES = {
    "owner@mimystouchup.test": "Demo Owner",
    "mimy@mimystouchup.test": "Mimy (demo)",
    "customer.one@example.test": "Ayesha Demo",
    "customer.two@example.test": "Nusrat Demo",
}


# (brand, fictional full name, public name, rating, review, Mimy's reply). Demo copy only.
DEMO_REVIEWS = [
    ("touchup", "Farhana Rahman", "Farhana R.", 5,
     "Mimy made me feel calm on the most hectic morning of my life. My makeup stayed perfect "
     "from the nikah to the last photo, and I still looked like me.", "Thank you, Farhana. "
     "It was a joy to be part of your day!"),
    ("touchup", "Tahmina Akter", "Tahmina A.", 5,
     "Booked Mimy for my holud and reception. Two completely different looks, both exactly what "
     "I imagined. The skin prep made such a difference.", ""),
    ("touchup", "Sadia Islam", "Sadia I.", 5,
     "She came to our venue in Sherpur and did me, my sister and my mother. On time, so "
     "organised, and the henna was beautiful.", ""),
    ("touchup", "Riya Chowdhury", "Riya C.", 4,
     "Lovely soft glam for my engagement. The quote was clear and chatting through the website "
     "made planning easy.", "Thank you, Riya! Congratulations again."),
    ("touchup", "Nadia Hossain", "Nadia H.", 5,
     "Everyone asked who did my makeup. It photographed beautifully in daylight and under the "
     "stage lights.", ""),
    ("ferry", "Mitu Begum", "Mitu B.", 5,
     "The silk saree is even prettier in person, and the colours are rich. Delivery to Dhaka "
     "took three days.", "So happy you love it, Mitu!"),
    ("ferry", "Shapla Khatun", "Shapla K.", 5,
     "Ordered a made-to-measure three-piece and the fit is perfect. Ferry checked every "
     "measurement with me before stitching.", ""),
    ("ferry", "Lamia Sultana", "Lamia S.", 4,
     "Soft cotton kurti, neat stitching and lovely block print. Will order again for Eid.", ""),
]
