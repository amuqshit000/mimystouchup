from django.conf import settings
from django.db import models


class OutboxMessage(models.Model):
    """An email to send, written in the same transaction as the business event that caused it.

    (event_key, recipient) is unique, so retries and repeated commands can never queue the same
    email twice. Coalescing (one chat email per 30 minutes) is done by putting the time window
    in the event key. The worker renders the templates in the recipient's language at send time.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENDING = "sending", "Sending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    event_key = models.CharField(max_length=200)
    recipient_email = models.EmailField()
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name="+")
    language = models.CharField(max_length=2, default="en")
    template = models.CharField(max_length=60)
    context = models.JSONField(default=dict)
    # Optional condition checked just before sending, e.g. {"unread": {...}}
    skip_if = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING,
                              db_index=True)
    available_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    lease_until = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    note = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["available_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["event_key", "recipient_email"],
                                    name="one_email_per_event_and_recipient"),
        ]

    def __str__(self):
        return f"{self.template} -> {self.recipient_email} ({self.status})"
