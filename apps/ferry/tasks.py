"""Ferry housekeeping (discovered by apps.jobs)."""

from datetime import timedelta

from django.utils import timezone

from apps.jobs.queue import periodic

from .models import Cart

GUEST_CART_DAYS = 30


@periodic("delete_old_guest_carts", every_seconds=6 * 60 * 60)
def delete_old_guest_carts():
    """Guest carts nobody touched for a month. Account carts are kept."""
    cutoff = timezone.now() - timedelta(days=GUEST_CART_DAYS)
    Cart.objects.filter(user__isnull=True, updated_at__lt=cutoff).delete()
