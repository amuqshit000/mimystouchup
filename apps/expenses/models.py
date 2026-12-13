"""Business expenses, per brand, optionally linked to the booking or order they were for. The
reports subtract them from money received to show net cash."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class Expense(models.Model):
    class Category(models.TextChoices):
        SUPPLIES = "supplies", _("Makeup and henna supplies")
        STOCK = "stock", _("Fabric and stock")
        TAILORING = "tailoring", _("Tailoring and making")
        PACKAGING = "packaging", _("Packaging")
        DELIVERY = "delivery", _("Courier and delivery")
        TRAVEL = "travel", _("Travel and transport")
        MARKETING = "marketing", _("Marketing and photos")
        EQUIPMENT = "equipment", _("Equipment")
        PREMISES = "premises", _("Rent and utilities")
        HELPERS = "helpers", _("Helpers and staff")
        FEES = "fees", _("Fees and charges")
        OTHER = "other", _("Other")

    class Method(models.TextChoices):
        CASH = "cash", _("Cash")
        BKASH = "bkash", _("bKash")
        BANK = "bank", _("Bank or card")
        OTHER = "other", _("Other")

    business = models.ForeignKey("core.Business", on_delete=models.PROTECT,
                                 related_name="expenses")
    spent_on = models.DateField(db_index=True)
    category = models.CharField(max_length=12, choices=Category.choices)
    description = models.CharField(max_length=200)
    paid_to = models.CharField(max_length=120, blank=True)
    amount_paisa = models.PositiveBigIntegerField()
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    # The booking or order it was for (same brand), when that's useful.
    request = models.ForeignKey("workflow.WorkRequest", null=True, blank=True,
                                on_delete=models.PROTECT, related_name="expenses")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-spent_on", "-pk"]
        constraints = [
            models.CheckConstraint(name="expense_amount_positive",
                                   condition=Q(amount_paisa__gt=0)),
        ]

    def __str__(self):
        return f"{self.spent_on} {self.description} {self.amount_paisa}"

    def snapshot(self) -> dict:
        return {"business": self.business_id, "spent_on": self.spent_on.isoformat(),
                "category": self.category, "description": self.description,
                "paid_to": self.paid_to, "amount_paisa": self.amount_paisa,
                "method": self.method, "request": self.request_id}
