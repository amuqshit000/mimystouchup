import uuid

from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    """Append-only record of staff changes to prices, confirmations, payments, refunds,
    permissions and moderation. Never store secrets or private photo bytes here."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="audit_events")
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=64)
    before = models.JSONField(default=dict, blank=True)
    after = models.JSONField(default=dict, blank=True)
    request_id = models.UUIDField(default=uuid.uuid4, editable=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["target_type", "target_id"])]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action} {self.target_type}#{self.target_id}"

    def save(self, *args, **kwargs):
        if self.pk and not self._state.adding:
            raise ValueError("Audit events are append-only")
        super().save(*args, **kwargs)

    @classmethod
    def record(cls, request, action, target, *, before=None, after=None):
        actor = getattr(request, "user", None)
        return cls.objects.create(
            actor=actor if actor and actor.is_authenticated else None,
            action=action,
            target_type=target._meta.label_lower,
            target_id=str(target.pk),
            before=before or {},
            after=after or {},
            ip_address=(request.META.get("REMOTE_ADDR") if request else None),
            **({"request_id": _as_uuid(getattr(request, "request_id", ""))}
               if getattr(request, "request_id", "") else {}),
        )


def _as_uuid(value: str) -> uuid.UUID:
    """The request's ID as a UUID (a proxy-supplied ID that isn't one is hashed into one)."""
    try:
        return uuid.UUID(value)
    except ValueError:
        return uuid.uuid5(uuid.NAMESPACE_URL, value)
