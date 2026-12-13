"""Background jobs for requests and conversations (discovered by apps.jobs)."""

import logging

from django.db import transaction
from django.utils import timezone

from apps.integrations import moderation_adapter
from apps.integrations.moderation import Verdict
from apps.jobs.queue import handler
from apps.notifications.outbox import coalesce_window, queue_email, staff_recipients

from .models import Photo

log = logging.getLogger(__name__)


@handler("moderate_photo")
def moderate_photo(payload):
    with transaction.atomic():
        photo = Photo.objects.select_for_update().filter(pk=payload["photo_id"]).first()
        if not photo or photo.status != Photo.Status.PENDING:
            return  # already decided (e.g. by staff) or deleted
        try:
            with photo.file.open("rb") as fh:
                result = moderation_adapter().classify(fh.read())
            verdict, reason = result.verdict, result.reason
        except Exception as exc:  # scanner outage: hold privately, text flow continues
            log.warning("Moderation unavailable for photo %s: %s", photo.pk, exc)
            verdict, reason = Verdict.HOLD, "scanner unavailable"
        photo.status = {Verdict.APPROVED: Photo.Status.APPROVED,
                        Verdict.REJECTED: Photo.Status.REJECTED}.get(verdict, Photo.Status.HELD)
        photo.moderation_reason = reason[:200]
        photo.reviewed_at = timezone.now()
        photo.save(update_fields=["status", "moderation_reason", "reviewed_at"])
        if photo.status == Photo.Status.HELD:
            window = coalesce_window()
            for staff in staff_recipients():
                queue_email(f"moderation-queue:{window}", staff, "staff_photo_review", {
                    "action_url": "/admin/moderation/"})
