"""Staff decisions on customer photos (approve or reject), audited."""

from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEvent

from .models import Photo


def staff_review_photo(*, photo_uuid, staff, approve: bool, reason: str = "",
                       http_request=None) -> Photo | None:
    with transaction.atomic():
        photo = Photo.objects.select_for_update().filter(uuid=photo_uuid).first()
        if photo is None:
            return None
        before = photo.status
        photo.status = Photo.Status.APPROVED if approve else Photo.Status.REJECTED
        photo.moderation_reason = (reason or ("approved by staff" if approve
                                              else "rejected by staff"))[:200]
        photo.reviewed_by = staff
        photo.reviewed_at = timezone.now()
        photo.save(update_fields=["status", "moderation_reason", "reviewed_by", "reviewed_at"])
        if http_request is not None:
            AuditEvent.record(http_request, "photo.moderated", photo,
                              before={"status": before},
                              after={"status": photo.status, "reason": photo.moderation_reason})
    return photo
