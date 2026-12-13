"""Quotes and invoices, shared by both businesses.

A Quote is one immutable revision of the commercial terms for a request. Revisions are numbered
1, 2, 3 ... per request; at most one is live (sent or accepted) at a time, enforced by the
database. A customer accepts one exact revision (QuoteAcceptance). An Invoice snapshots the
confirmed terms when an appointment is confirmed (or, later, a Ferry order is placed); it is
never edited afterwards, only voided or amended by a new document.
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.translation import TranslatedModel


class ImmutableRecord(models.Model):
    """Rows that may only change the listed status fields after creation."""

    MUTABLE_FIELDS: frozenset[str] = frozenset()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            fields = kwargs.get("update_fields")
            if fields is None or not set(fields) <= self.MUTABLE_FIELDS:
                raise ValueError(f"{self._meta.label} is immutable once issued")
        super().save(*args, **kwargs)


class PaymentMethod(models.TextChoices):
    BKASH = "bkash", _("bKash")
    COD = "cod", _("Cash on delivery")


# Cash on delivery: the owner's rule is 25-50% of the item price, plus delivery, upfront.
COD_ADVANCE_RANGE = (25, 50)


class Quote(ImmutableRecord):
    class Status(models.TextChoices):
        SENT = "sent", _("Waiting for your answer")
        ACCEPTED = "accepted", _("Accepted")
        CHANGES_REQUESTED = "changes", _("Changes requested")
        SUPERSEDED = "superseded", _("Replaced by a newer version")
        EXPIRED = "expired", _("Expired")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    LIVE = (Status.SENT, Status.ACCEPTED)
    MUTABLE_FIELDS = frozenset({"status", "status_changed_at"})

    request = models.ForeignKey("workflow.WorkRequest", on_delete=models.PROTECT,
                                related_name="quotes")
    revision = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SENT,
                              db_index=True)
    submission_key = models.UUIDField(default=uuid.uuid4)
    # Beauty terms: the service time. The calendar reservation adds the travel buffers.
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    travel_before_minutes = models.PositiveSmallIntegerField(default=0)
    travel_after_minutes = models.PositiveSmallIntegerField(default=0)
    subtotal_paisa = models.PositiveBigIntegerField()
    discount_paisa = models.PositiveBigIntegerField(default=0)
    total_paisa = models.PositiveBigIntegerField()
    valid_until = models.DateTimeField()
    note = models.TextField(max_length=2000, blank=True)
    # Ferry terms: how the customer pays and when the order can be ready.
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices, blank=True)
    advance_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    lead_time = models.CharField(max_length=120, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    status_changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["request", "-revision"]
        constraints = [
            models.UniqueConstraint(fields=["request", "revision"], name="quote_revision_unique"),
            models.UniqueConstraint(fields=["request", "submission_key"],
                                    name="one_quote_per_submission"),
            # A placed Ferry order keeps its accepted agreement while a proposed change (a new
            # sent revision) waits for the customer, so "live" is one sent + one accepted.
            models.UniqueConstraint(fields=["request"], condition=Q(status="sent"),
                                    name="one_sent_quote_per_request"),
            models.UniqueConstraint(fields=["request"], condition=Q(status="accepted"),
                                    name="one_accepted_quote_per_request"),
            models.CheckConstraint(name="quote_advance_percent_1_to_100",
                                   condition=Q(advance_percent__isnull=True)
                                   | Q(advance_percent__gte=1, advance_percent__lte=100)),
            models.CheckConstraint(name="quote_cod_advance_25_to_50",
                                   condition=~Q(payment_method="cod")
                                   | Q(advance_percent__gte=COD_ADVANCE_RANGE[0],
                                       advance_percent__lte=COD_ADVANCE_RANGE[1])),
            models.CheckConstraint(name="quote_total_is_subtotal_minus_discount",
                                   condition=Q(total_paisa=F("subtotal_paisa")
                                               - F("discount_paisa"))),
            models.CheckConstraint(name="quote_times_in_order",
                                   condition=Q(starts_at__isnull=True)
                                   | Q(ends_at__gt=F("starts_at"))),
        ]

    def __str__(self):
        return f"{self.request.reference} quote v{self.revision}"

    @property
    def is_live(self) -> bool:
        return self.status in self.LIVE

    @property
    def ferry_plan(self):
        """Ferry quotes: what is paid upfront and what is left (a PaymentPlan)."""
        if not self.payment_method:
            return None
        from apps.ferry.orders import quote_plan

        return quote_plan(self)

    @property
    def reserved_from(self):
        from datetime import timedelta

        return self.starts_at - timedelta(minutes=self.travel_before_minutes)

    @property
    def reserved_until(self):
        from datetime import timedelta

        return self.ends_at + timedelta(minutes=self.travel_after_minutes)


class LineKind(models.TextChoices):
    SERVICE = "service", _("Service")
    TRAVEL = "travel", _("Travel")
    GARMENT = "garment", _("Item")
    DELIVERY = "delivery", _("Delivery")
    OTHER = "other", _("Other")


class QuoteLine(TranslatedModel, ImmutableRecord):
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(max_length=10, choices=LineKind.choices)
    service = models.ForeignKey("beauty.Service", null=True, blank=True,
                                on_delete=models.PROTECT, related_name="+")
    description_en = models.CharField(max_length=200)
    description_bn = models.CharField(max_length=200, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price_paisa = models.PositiveBigIntegerField()
    amount_paisa = models.PositiveBigIntegerField()
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]
        constraints = [
            models.CheckConstraint(name="quote_line_amount_is_qty_times_price",
                                   condition=Q(amount_paisa=F("quantity")
                                               * F("unit_price_paisa"))),
            models.CheckConstraint(name="quote_line_quantity_positive",
                                   condition=Q(quantity__gte=1)),
        ]

    def __str__(self):
        return f"{self.description_en} x {self.quantity}"


class QuoteAcceptance(models.Model):
    """The customer's acceptance of one exact revision."""

    quote = models.OneToOneField(Quote, on_delete=models.PROTECT, related_name="acceptance")
    accepted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="+")
    accepted_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"{self.quote} accepted"


class Invoice(TranslatedModel, ImmutableRecord):
    """Snapshot of the confirmed commercial details. Payment status is shown separately and is
    derived from verified payments (Ferry payments arrive in a later phase)."""

    class Status(models.TextChoices):
        ISSUED = "issued", _("Issued")
        VOID = "void", _("Cancelled")

    MUTABLE_FIELDS = frozenset({"status", "voided_at", "void_reason"})

    reference = models.CharField(max_length=24, unique=True, editable=False)
    business = models.ForeignKey("core.Business", on_delete=models.PROTECT, related_name="+")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="invoices")
    request = models.ForeignKey("workflow.WorkRequest", on_delete=models.PROTECT,
                                related_name="invoices")
    # Origin: exactly one, a confirmed appointment or a placed Ferry order.
    appointment = models.ForeignKey("beauty.Appointment", null=True, blank=True,
                                    on_delete=models.PROTECT, related_name="invoices")
    order = models.ForeignKey("ferry.FerryOrder", null=True, blank=True,
                              on_delete=models.PROTECT, related_name="invoices")
    # The agreed revision. A Ferry checkout order is priced from the catalogue: no quote.
    quote = models.ForeignKey(Quote, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="invoices")
    amends = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT,
                               related_name="amendments")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ISSUED)
    issued_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.CharField(max_length=200, blank=True)

    # Snapshot
    business_name_en = models.CharField(max_length=120)
    business_name_bn = models.CharField(max_length=120, blank=True)
    business_address_en = models.CharField(max_length=255, blank=True)
    business_address_bn = models.CharField(max_length=255, blank=True)
    business_phone = models.CharField(max_length=30, blank=True)
    business_email = models.EmailField(blank=True)
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=30, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    location_en = models.CharField(max_length=600, blank=True)
    location_bn = models.CharField(max_length=600, blank=True)
    subtotal_paisa = models.PositiveBigIntegerField()
    discount_paisa = models.PositiveBigIntegerField(default=0)
    tax_label = models.CharField(max_length=60, blank=True)
    tax_paisa = models.PositiveBigIntegerField(default=0)
    total_paisa = models.PositiveBigIntegerField()
    # e.g. "Cash on delivery: ৳720 upfront, ৳1,400 on delivery"
    payment_terms_en = models.CharField(max_length=300, blank=True)
    payment_terms_bn = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            models.UniqueConstraint(fields=["appointment"], condition=Q(amends__isnull=True),
                                    name="one_initial_invoice_per_appointment"),
            models.UniqueConstraint(fields=["order"], condition=Q(amends__isnull=True),
                                    name="one_initial_invoice_per_order"),
            models.CheckConstraint(name="invoice_has_one_origin",
                                   condition=Q(appointment__isnull=False, order__isnull=True)
                                   | Q(appointment__isnull=True, order__isnull=False)),
            models.CheckConstraint(name="invoice_total_adds_up",
                                   condition=Q(total_paisa=F("subtotal_paisa")
                                               - F("discount_paisa") + F("tax_paisa"))),
        ]

    def __str__(self):
        return self.reference

    def get_absolute_url(self):
        return reverse("account:invoice_detail", args=[self.reference])

    def get_staff_url(self):
        return reverse("dashboard:invoice_detail", args=[self.reference])

    @property
    def verified_paisa(self) -> int:
        """Verified payments counted towards the order this invoice is for; for a beauty
        booking, the money Mimy recorded as received."""
        if self.order_id is None:
            from apps.payments.receipts import received_for

            return min(received_for(self), self.total_paisa)
        return min(self.order.verified_paisa, self.total_paisa)

    @property
    def is_ferry(self) -> bool:
        return self.order_id is not None

    @property
    def balance_due_paisa(self) -> int:
        if self.status == self.Status.VOID:
            return 0
        return max(self.total_paisa - self.verified_paisa, 0)


class InvoiceLine(TranslatedModel, ImmutableRecord):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(max_length=10, choices=LineKind.choices)
    description_en = models.CharField(max_length=200)
    description_bn = models.CharField(max_length=200, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price_paisa = models.PositiveBigIntegerField()
    amount_paisa = models.PositiveBigIntegerField()
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]
        constraints = [
            models.CheckConstraint(name="invoice_line_amount_is_qty_times_price",
                                   condition=Q(amount_paisa=F("quantity")
                                               * F("unit_price_paisa"))),
        ]

    def __str__(self):
        return f"{self.description_en} x {self.quantity}"
