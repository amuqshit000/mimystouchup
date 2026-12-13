"""Shared workflow records used by both businesses.

Every beauty enquiry and Ferry request is a WorkRequest with exactly one typed child
(BeautyEnquiry in apps.beauty, FerryRequest in apps.ferry) and exactly one private Thread.
Customer and business ownership live on the WorkRequest and are inherited by everything below.
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .storage import private_storage


class ReferenceCounter(models.Model):
    """Gap-tolerant sequence per scope (e.g. 'MT-2026'), allocated under a row lock."""

    scope = models.CharField(max_length=40, unique=True)
    value = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.scope}={self.value}"


class RequestKind(models.TextChoices):
    BEAUTY = "beauty", _("Beauty enquiry")
    FERRY = "ferry", _("Ferry request")


class RequestStatus(models.TextChoices):
    RECEIVED = "received", _("Received")
    DISCUSSING = "discussing", _("Discussing")
    QUOTED = "quoted", _("Quoted")
    ACCEPTED = "accepted", _("Quote accepted")
    CONFIRMED = "confirmed", _("Confirmed")
    COMPLETED = "completed", _("Completed")
    DECLINED = "declined", _("Declined")
    CANCELLED = "cancelled", _("Cancelled")
    EXPIRED = "expired", _("Expired")


OPEN_STATUSES = {
    RequestStatus.RECEIVED, RequestStatus.DISCUSSING, RequestStatus.QUOTED,
    RequestStatus.ACCEPTED, RequestStatus.CONFIRMED,
}


class WorkRequest(models.Model):
    reference = models.CharField(max_length=20, unique=True, editable=False)
    kind = models.CharField(max_length=10, choices=RequestKind.choices)
    business = models.ForeignKey("core.Business", on_delete=models.PROTECT,
                                 related_name="requests")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="requests")
    status = models.CharField(max_length=20, choices=RequestStatus.choices,
                              default=RequestStatus.RECEIVED, db_index=True)
    # Idempotency: the same form submission (double click, retry) creates one request only.
    submission_key = models.UUIDField(default=uuid.uuid4, editable=False)
    language = models.CharField(max_length=2, default="en")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    status_changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "submission_key"],
                                    name="one_request_per_submission"),
        ]

    def __str__(self):
        return self.reference

    def get_absolute_url(self):
        return reverse("account:request_detail", args=[self.reference])

    @property
    def is_open(self) -> bool:
        return self.status in OPEN_STATUSES

    def get_staff_url(self):
        return reverse("dashboard:request_detail", args=[self.reference])

    @property
    def detail(self):
        """The typed child (BeautyEnquiry or FerryRequest)."""
        return getattr(self, "beautyenquiry", None) or getattr(self, "ferryrequest", None)

    def customer_status_label(self) -> str:
        if self.status == RequestStatus.ACCEPTED and self.kind == RequestKind.BEAUTY:
            return str(_("Awaiting artist confirmation"))
        if self.status == RequestStatus.CONFIRMED and self.kind == RequestKind.FERRY:
            return str(_("Order placed"))
        return self.get_status_display()


class RequestEvent(models.Model):
    """Every status change and notable update, kept for the customer's history."""

    request = models.ForeignKey(WorkRequest, on_delete=models.CASCADE, related_name="events")
    created_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="+")
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20, blank=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.request_id}: {self.from_status or '-'} -> {self.to_status}"


class Thread(models.Model):
    """The one private conversation for a request."""

    request = models.OneToOneField(WorkRequest, on_delete=models.CASCADE, related_name="thread")
    # Incremented on staff takeover; queued automatic replies compare it before publishing.
    revision = models.PositiveIntegerField(default=1)
    needs_human = models.BooleanField(default=False)
    ai_paused = models.BooleanField(default=False)
    staff_owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="owned_threads")
    last_message_at = models.DateTimeField(null=True, blank=True, db_index=True)

    def __str__(self):
        return f"Thread {self.request.reference}"

    @property
    def business(self):
        return self.request.business

    @property
    def customer(self):
        return self.request.customer


class Message(models.Model):
    class Sender(models.TextChoices):
        CUSTOMER = "customer", _("Customer")
        STAFF = "staff", _("Staff")
        AI = "ai", _("Automatic reply")
        SYSTEM = "system", _("Update")

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField(max_length=10, choices=Sender.choices)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name="+")
    body = models.TextField(max_length=4000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.CheckConstraint(
                name="message_author_matches_sender",
                condition=(Q(sender__in=["customer", "staff"], author__isnull=False)
                           | Q(sender__in=["ai", "system"], author__isnull=True)),
            ),
        ]

    def __str__(self):
        return f"{self.get_sender_display()} @ {self.created_at:%Y-%m-%d %H:%M}"


class ThreadReadState(models.Model):
    """How far each participant has read. Unread = messages from others after this point."""

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="read_states")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="thread_reads")
    last_read_message_id = models.BigIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["thread", "user"], name="one_read_state_per_user"),
        ]

    def __str__(self):
        return f"thread {self.thread_id} read by {self.user_id} to {self.last_read_message_id}"


def private_photo_path(instance, filename):
    return f"photos/{instance.uuid.hex[:2]}/{instance.uuid.hex}.{instance.extension}"


class Photo(models.Model):
    """A customer upload (chat, inspiration or reference photo). Stored privately with a random
    name after full decoding, metadata stripping and re-encoding. Nobody but staff can see it
    until moderation approves it; every request is checked against the request's owner."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Checking")
        APPROVED = "approved", _("Approved")
        HELD = "held", _("Waiting for review")
        REJECTED = "rejected", _("Not accepted")

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    request = models.ForeignKey(WorkRequest, on_delete=models.CASCADE, related_name="photos")
    message = models.ForeignKey(Message, null=True, blank=True, on_delete=models.CASCADE,
                                related_name="photos")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="+")
    purpose = models.CharField(max_length=20, default="chat")  # chat, inspiration, reference
    file = models.FileField(upload_to=private_photo_path, storage=private_storage, max_length=200)
    extension = models.CharField(max_length=5)
    content_type = models.CharField(max_length=30)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    size_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING,
                              db_index=True)
    moderation_reason = models.CharField(max_length=200, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"Photo {self.uuid} ({self.status})"

    def get_url(self):
        return reverse("workflow:photo", args=[self.uuid])
