"""Create the resized WebP copies for every public image (safe to run repeatedly)."""

from django.apps import apps
from django.core.management.base import BaseCommand

from apps.core.images import PUBLIC_IMAGE_FIELDS, build_variants


class Command(BaseCommand):
    help = "Build resized copies of public images (services, portfolio, products, brand)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Rebuild existing copies")

    def handle(self, *args, force=False, **options):
        total = 0
        for label, fields in PUBLIC_IMAGE_FIELDS.items():
            for obj in apps.get_model(label).objects.all():
                for field in fields:
                    fieldfile = getattr(obj, field)
                    if fieldfile:
                        total += len(build_variants(fieldfile.name, fieldfile.storage,
                                                    force=force))
        self.stdout.write(self.style.SUCCESS(f"{total} resized copies ready"))
