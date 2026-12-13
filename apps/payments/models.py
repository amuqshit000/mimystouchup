"""Ferry money records, kept separate from orders and invoices.

- Obligation: an amount the customer owes for an order, and when (advance now, balance before
  dispatch, cash on delivery). Recreated for what is still open when an order is amended.
- Payment: one attempt to pay: a bKash transaction ID the customer submitted, or cash the courier
  collected. It stays unverified until staff check it against the money actually received.
- Allocation: how much of a verified payment counts towards which obligation.
- Refund: money returned to the customer (recorded by staff; the transfer happens outside).

The website never asks for a bKash PIN or one-time code, only the transaction ID.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q, Sum
from django.utils.translation import gettext_lazy as _


class Obligation(models.Model):
    class Kind(models.TextChoices):
        UPFRONT = "upfront", _("Payment before we start")
        BALANCE = "balance", _("Balance before dispatch")
        COD = "cod", _("Cash on delivery")

    class Status(models.TextChoices):
        OPEN = "open", _("To pay")
        PAID = "paid", _("Paid")
        CANCELLED = "cancelled", _("No longer due")

    order = models.ForeignKey("ferry.FerryOrder", on_delete=models.CASCADE,
                              related_name="obligations")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    method = models.CharField(max_length=10)  # bkash | cash
    amount_paisa = models.PositiveBigIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN,
                              db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.CheckConstraint(name="obligation_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
            models.UniqueConstraint(fields=["order", "kind"], condition=Q(status="open"),
                                    name="one_open_obligation_per_kind"),
        ]

    def __str__(self):
        return f"{self.order_id} {self.kind} {self.amount_paisa}"

    @property
    def paid_paisa(self) -> int:
        return self.allocations.aggregate(total=Sum("amount_paisa"))["total"] or 0

    @property
    def remaining_paisa(self) -> int:
        return max(self.amount_paisa - self.paid_paisa, 0)


class Payment(models.Model):
    class Method(models.TextChoices):
        BKASH = "bkash", _("bKash")
        CASH = "cash", _("Cash on delivery")

    class Status(models.TextChoices):
        PENDING = "pending", _("Being checked")
        VERIFIED = "verified", _("Verified")
        REJECTED = "rejected", _("Not accepted")

    order = models.ForeignKey("ferry.FerryOrder", on_delete=models.PROTECT,
                              related_name="payments")
    obligation = models.ForeignKey(Obligation, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="payments")
    method = models.CharField(max_length=10, choices=Method.choices)
    # bKash transaction ID (TrxID), upper-case. Cash: blank.
    reference = models.CharField(max_length=20, blank=True)
    sender_number = models.CharField(max_length=20, blank=True,
                                     help_text="bKash number the customer paid from")
    courier = models.CharField(max_length=80, blank=True)
    amount_paisa = models.PositiveBigIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING,
                              db_index=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True,
                                     on_delete=models.SET_NULL, related_name="+")
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=300, blank=True)
    replaces = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="correction")
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-submitted_at", "-pk"]
        constraints = [
            models.CheckConstraint(name="payment_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
            # A transaction ID can be waiting or verified only once, across all orders.
            models.UniqueConstraint(fields=["method", "reference"],
                                    condition=Q(status__in=["pending", "verified"])
                                    & ~Q(reference=""),
                                    name="payment_reference_used_once"),
            models.CheckConstraint(name="bkash_payment_has_reference",
                                   condition=~Q(method="bkash") | ~Q(reference="")),
        ]

    def __str__(self):
        return f"{self.get_method_display()} {self.reference or ''} {self.amount_paisa}"

    @property
    def allocated_paisa(self) -> int:
        return self.allocations.aggregate(total=Sum("amount_paisa"))["total"] or 0


class Allocation(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="allocations")
    obligation = models.ForeignKey(Obligation, on_delete=models.PROTECT,
                                   related_name="allocations")
    amount_paisa = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["payment", "obligation"],
                                    name="one_allocation_per_payment_obligation"),
            models.CheckConstraint(name="allocation_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
        ]

    def __str__(self):
        return f"{self.payment_id} -> {self.obligation_id}: {self.amount_paisa}"


class Refund(models.Model):
    order = models.ForeignKey("ferry.FerryOrder", on_delete=models.PROTECT,
                              related_name="refunds")
    amount_paisa = models.PositiveBigIntegerField()
    method = models.CharField(max_length=10, choices=Payment.Method.choices)
    reference = models.CharField(max_length=40, blank=True)
    note = models.CharField(max_length=300, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(name="refund_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
        ]

    def __str__(self):
        return f"Refund {self.amount_paisa} for {self.order_id}"


class BookingReceipt(models.Model):
    """Money Mimy received for a beauty booking (usually cash on the day, sometimes bKash).
    Recording it is the check: it counts as received straight away. A mistake is voided, not
    deleted."""

    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        BKASH = "bkash", _("bKash")
        BANK = "bank", _("Bank or card")

    invoice = models.ForeignKey("billing.Invoice", on_delete=models.PROTECT,
                                related_name="receipts")
    amount_paisa = models.PositiveBigIntegerField()
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    received_on = models.DateField()
    # bKash transaction ID, if paid by bKash (upper-case).
    reference = models.CharField(max_length=20, blank=True)
    note = models.CharField(max_length=300, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name="+")
    void_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["received_on", "pk"]
        constraints = [
            models.CheckConstraint(name="receipt_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
            models.UniqueConstraint(fields=["method", "reference"],
                                    condition=Q(voided_at__isnull=True) & ~Q(reference=""),
                                    name="receipt_reference_used_once"),
        ]

    def __str__(self):
        return f"{self.invoice_id} {self.amount_paisa}"

    @property
    def is_void(self) -> bool:
        return self.voided_at is not None
