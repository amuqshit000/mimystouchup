"""Pre-launch checklist: what still blocks going public, and what is recommended.

    uv run manage.py launch_check

Exits with status 1 while anything blocks the launch, so it can gate a deployment script.
"""

from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.beauty.models import Artist, GalleryItem, Service
from apps.core.models import Business
from apps.notifications.models import OutboxMessage

DEMO_DOMAINS = ("@example.test", "@mimystouchup.test")


def run_checks() -> tuple[list[str], list[str]]:
    """(blockers, recommendations) as human-readable lines."""
    block: list[str] = []
    warn: list[str] = []

    # --- configuration --------------------------------------------------------------------
    if settings.DEBUG:
        block.append("DEBUG is on. Use config.settings.prod on the live server.")
    if len(settings.SECRET_KEY) < 40 or "insecure" in settings.SECRET_KEY:
        block.append("DJANGO_SECRET_KEY is short or a development key.")
    site = urlsplit(settings.SITE_URL)
    if site.scheme != "https" or site.hostname in (None, "localhost", "127.0.0.1"):
        block.append(f"SITE_URL is {settings.SITE_URL!r}; it must be the public https address.")
    if not [h for h in settings.ALLOWED_HOSTS if h not in ("localhost", "127.0.0.1", "[::1]")]:
        block.append("DJANGO_ALLOWED_HOSTS doesn't include the domain.")
    backend = settings.EMAIL_BACKEND.rsplit(".", 2)[-2]
    if backend in ("console", "locmem", "filebased", "dummy") or \
            settings.EMAIL_HOST in ("localhost", "127.0.0.1", "mailpit"):
        block.append("Email goes to a local catcher; configure the real email provider.")
    if settings.DEFAULT_FROM_EMAIL.rstrip(">").endswith(".test"):
        block.append(f"DEFAULT_FROM_EMAIL is a test address ({settings.DEFAULT_FROM_EMAIL}).")
    executor = MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        block.append("Database migrations are not applied (manage.py migrate).")

    # --- accounts ---------------------------------------------------------------------------
    demo = User.objects.filter(email__iregex=r"(@example\.test|@mimystouchup\.test)$")
    if demo.exists():
        block.append(f"{demo.count()} demo accounts exist (e.g. {demo.first().email}). "
                     "The live site should start from setup_site, not seed_demo.")
    if not User.objects.filter(role=Role.OWNER, is_active=True).exists():
        block.append("No owner account (manage.py createsuperuser).")
    if not User.objects.filter(role=Role.MANAGER, is_active=True).exists():
        warn.append("No business manager account for Mimy yet (staff alerts go to the owner).")
    artist = Artist.default()
    if artist is None:
        block.append("No default artist (manage.py setup_site).")
    elif artist.user_id is None:
        warn.append("Mimy's artist profile isn't linked to her account "
                    "(setup_site --artist-email ...).")

    # --- content ------------------------------------------------------------------------------
    touchup = Business.touchup()
    if touchup is None:
        block.append("Brands are missing (manage.py setup_site).")
    else:
        if not (touchup.contact_phone or touchup.whatsapp_number or touchup.messenger_url):
            block.append("No phone, WhatsApp or Messenger contact for Mimy's Touchup.")
        if not touchup.address_en:
            warn.append("Studio address is empty.")
        if not touchup.contact_email or touchup.contact_email.endswith(".test"):
            block.append("Public contact email is missing or a test address.")
        for field, label in (("portrait", "Mimy's portrait"), ("logo", "Logo"),
                             ("about_en", "About text (English)"),
                             ("about_bn", "About text (Bangla)"),
                             ("meta_description_en", "Search description (English)"),
                             ("meta_description_bn", "Search description (Bangla)"),
                             ("maps_url", "Map link"),
                             ("opening_hours_en", "Opening hours")):
            if not getattr(touchup, field):
                warn.append(f"{label} not set (System admin → Businesses).")
    services = Service.objects.published()
    if not services.exists():
        block.append("No published services.")
    for service in services:
        if not service.image:
            warn.append(f"Service '{service.name_en}' has no photo.")
        if not service.name_bn or not service.summary_bn:
            warn.append(f"Service '{service.name_en}' is missing Bangla copy.")
    gallery = GalleryItem.objects.published()
    if gallery.count() < 6:
        warn.append(f"Only {gallery.count()} portfolio photos are published (6+ recommended).")
    if gallery.filter(alt_en__icontains="demo").exists() or \
            services.filter(image_alt_en__icontains="demo").exists():
        block.append("Demo placeholder images are still published.")
    if gallery.filter(alt_bn="").exists():
        warn.append("Some portfolio photos have no Bangla description.")

    from apps.ferry.models import DeliveryZone

    if not DeliveryZone.objects.filter(is_active=True).exists():
        warn.append("No Ferry delivery areas yet (System admin → Delivery areas).")
    ferry = Business.ferry()
    if ferry is not None:
        policies = ferry.policies_en + ferry.policies_bn
        if ferry.checkout_enabled and not (ferry.policies_en and ferry.policies_bn):
            block.append("Ferry checkout is on but the return, exchange and cancellation policy "
                         "is missing in English or Bangla (System admin → Businesses → Ferry).")
        if "[demo]" in policies or "[ডেমো]" in policies:
            block.append("Ferry's policy is still the demo placeholder.")
        adapter = settings.INTEGRATIONS["PAYMENT_ADAPTER"]
        if ferry.checkout_enabled and adapter.endswith("SimulatedBkashAdapter"):
            block.append("Ferry checkout is on but payments still use the simulated bKash "
                         "details (set PAYMENT_ADAPTER and BKASH_RECIPIENT_NUMBER).")
        if adapter.endswith("ManualBkashAdapter") and not settings.BKASH_RECIPIENT_NUMBER:
            block.append("BKASH_RECIPIENT_NUMBER is empty.")
        if not (ferry.whatsapp_number or ferry.messenger_url):
            warn.append("Ferry has no WhatsApp number or Messenger link for sending carts.")

    # --- operations ---------------------------------------------------------------------------
    stale = OutboxMessage.objects.filter(status=OutboxMessage.Status.PENDING,
                                         available_at__lt=timezone.now() - timedelta(minutes=15))
    if stale.exists():
        warn.append(f"{stale.count()} emails have waited over 15 minutes: is the worker running?")
    failed = OutboxMessage.objects.filter(status=OutboxMessage.Status.FAILED)
    if failed.exists():
        warn.append(f"{failed.count()} emails failed permanently (System admin → Outbox).")
    return block, warn


class Command(BaseCommand):
    help = "List what still blocks the public launch."

    def handle(self, *args, **options):
        # A Windows console (cp1252) can't print ✗, • or →: show a placeholder instead of crashing.
        stream = getattr(self.stdout, "_out", None)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
        block, warn = run_checks()
        if block:
            self.stdout.write(self.style.ERROR(f"Blocks the launch ({len(block)}):"))
            for line in block:
                self.stdout.write(f"  ✗ {line}")
        if warn:
            self.stdout.write(self.style.WARNING(f"Recommended ({len(warn)}):"))
            for line in warn:
                self.stdout.write(f"  • {line}")
        if not block:
            self.stdout.write(self.style.SUCCESS("Nothing blocks the launch."))
        if block:
            raise SystemExit(1)
