"""Discount codes for Ferry website checkout.

A code takes a percentage or a fixed amount off the item price (never the delivery fee). Mimy
sets who may use it, when, a minimum spend and how many times it can be used in total and per
customer. A Redemption records each use on an order; a cancelled order gives the use back.
Beauty bookings and custom quotes keep using the discount field in the quote, set by Mimy.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class DiscountCode(models.Model):
    class Kind(models.TextChoices):
        PERCENT = "percent", _("Percentage off")
        AMOUNT = "amount", _("Fixed amount off")

    class Eligibility(models.TextChoices):
        EVERYONE = "everyone", _("Everyone")
        FIRST_ORDER = "first", _("First order only")
        LISTED = "listed", _("Only the customers listed")

    code = models.CharField(max_length=20, unique=True,
                            help_text="Letters, digits and dashes; customers can type it in "
                                      "any case.")
    description = models.CharField(max_length=200, blank=True,
                                   help_text="Private note, e.g. which post or event it's for.")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PERCENT)
    percent = models.PositiveSmallIntegerField(null=True, blank=True)
    amount_paisa = models.PositiveBigIntegerField(null=True, blank=True)
    # Percentage codes: the most a single order can save (optional).
    max_discount_paisa = models.PositiveBigIntegerField(null=True, blank=True)
    min_items_paisa = models.PositiveBigIntegerField(default=0)
    eligibility = models.CharField(max_length=10, choices=Eligibility.choices,
                                   default=Eligibility.EVERYONE)
    customers = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    # Inclusive dates in Bangladesh time; empty means no limit.
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    max_redemptions = models.PositiveIntegerField(null=True, blank=True)
    max_per_customer = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active", "-created_at"]
        constraints = [
            models.CheckConstraint(
                name="discount_percent_1_to_90",
                condition=~Q(kind="percent") | Q(percent__gte=1, percent__lte=90)),
            models.CheckConstraint(
                name="discount_amount_positive",
                condition=~Q(kind="amount") | Q(amount_paisa__gt=0)),
            models.CheckConstraint(
                name="discount_dates_in_order",
                condition=Q(starts_on__isnull=True) | Q(ends_on__isnull=True)
                | Q(ends_on__gte=models.F("starts_on"))),
            models.CheckConstraint(name="discount_per_customer_positive",
                                   condition=Q(max_per_customer__gte=1)),
        ]

    def __str__(self):
        return self.code

    @property
    def used_count(self) -> int:
        return self.redemptions.filter(released_at__isnull=True).count()


class Redemption(models.Model):
    code = models.ForeignKey(DiscountCode, on_delete=models.PROTECT, related_name="redemptions")
    order = models.OneToOneField("ferry.FerryOrder", on_delete=models.PROTECT,
                                 related_name="redemption")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="+")
    discount_paisa = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    # The order was cancelled: this use no longer counts towards the limits.
    released_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} on {self.order_id}"
