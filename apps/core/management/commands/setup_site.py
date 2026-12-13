"""First-time setup of the real (production) database. Safe to run repeatedly; it never
overwrites anything staff have edited and creates no demo accounts, bookings or photos.

    uv run manage.py setup_site
    uv run manage.py createsuperuser            # the owner account

Creates the two brands (with the starting contact details and Ferry policy from
apps/core/site_defaults.py, filled only where a field is empty or a demo placeholder), the
travel areas, Mimy's artist profile and the services as unpublished drafts. Mimy then adds
prices, photos and wording in /system-admin/ and publishes each service when it is ready.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User
from apps.beauty.models import Artist, Service, TravelArea
from apps.core.models import Business
from apps.core.money import taka_to_paisa
from apps.core.site_defaults import CONTACT, POLICY, is_placeholder

from .seed_demo import SERVICES

TRAVEL_AREAS = [("Mymensingh city", "ময়মনসিংহ শহর"), ("Nakla", "নকলা"),
                ("Sherpur city", "শেরপুর শহর")]


class Command(BaseCommand):
    help = "Create brands, travel areas, the artist and draft services for a new site."

    def add_arguments(self, parser):
        parser.add_argument("--artist-email", help="Link Mimy's artist profile to this account")

    def handle(self, *args, artist_email=None, **options):
        created = []
        with transaction.atomic():
            for slug, defaults in (
                (Business.Slug.TOUCHUP, {
                    "name_en": "Mimy's Touchup", "name_bn": "মিমি'স টাচআপ",
                    "tagline_en": "Bridal makeup, henna and hairstyling",
                    "tagline_bn": "ব্রাইডাল মেকআপ, মেহেদি ও হেয়ারস্টাইল"}),
                (Business.Slug.FERRY, {
                    "name_en": "Ferry", "name_bn": "ফেরি",
                    "tagline_en": "Sarees, kurtis and women's outfits",
                    "tagline_bn": "শাড়ি, কুর্তি ও মেয়েদের পোশাক"}),
            ):
                business, new = Business.objects.get_or_create(slug=slug, defaults=defaults)
                if new:
                    created.append(f"business {slug}")
                # Contact details and policy: only fill fields that are empty or a placeholder.
                start = {**CONTACT.get(slug, {}), **POLICY.get(slug, {})}
                filled = [f for f, v in start.items() if is_placeholder(f, getattr(business, f))]
                for field in filled:
                    setattr(business, field, start[field])
                if filled:
                    business.save(update_fields=filled)
                    created.append(f"{slug}: {', '.join(filled)}")
            for order, (en, bn) in enumerate(TRAVEL_AREAS):
                _obj, new = TravelArea.objects.get_or_create(
                    name_en=en, defaults={"name_bn": bn, "sort_order": order})
                if new:
                    created.append(f"travel area {en}")
            artist = Artist.objects.filter(is_default=True).first()
            if artist is None:
                artist = Artist.objects.create(display_name="Mimy", is_default=True)
                created.append("artist Mimy")
            if artist_email:
                user = User.objects.filter(email__iexact=artist_email).first()
                if user is None:
                    self.stderr.write(f"No account with {artist_email} yet; sign up first.")
                else:
                    if user.role == Role.CUSTOMER:
                        user.role = Role.MANAGER
                        user.save(update_fields=["role", "is_staff"])
                    artist.user = user
                    artist.save(update_fields=["user"])
            for order, (slug, cat, en, bn, sen, sbn, taka, minutes, travel) in enumerate(SERVICES):
                _obj, new = Service.objects.get_or_create(slug=slug, defaults={
                    "category": cat, "name_en": en, "name_bn": bn, "summary_en": sen,
                    "summary_bn": sbn, "starting_price_paisa": taka_to_paisa(taka),
                    "typical_duration_minutes": minutes, "offers_travel": travel,
                    "is_published": False, "sort_order": order})
                if new:
                    created.append(f"draft service {en}")
        for line in created:
            self.stdout.write(f"  + {line}")
        self.stdout.write(self.style.SUCCESS(
            "Site structure ready. Services are unpublished drafts: check prices, add photos "
            "and publish them in /system-admin/. Then run: manage.py launch_check"))
