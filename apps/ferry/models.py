from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.billing.models import PaymentMethod
from apps.core.translation import TranslatedModel


class ProductCategory(models.TextChoices):
    SAREE = "saree", _("Sarees")
    KURTI = "kurti", _("Kurtis")
    OUTFIT = "outfit", _("Women's outfits")


class ProductQuerySet(models.QuerySet):
    def listed(self):
        return self.filter(is_listed=True)


class Product(TranslatedModel):
    class Availability(models.TextChoices):
        READY = "ready", _("Ready stock")
        PREORDER = "preorder", _("Preorder")
        CUSTOM = "custom", _("Custom made")

    slug = models.SlugField(max_length=80, unique=True)
    category = models.CharField(max_length=20, choices=ProductCategory.choices)
    availability = models.CharField(max_length=20, choices=Availability.choices)
    name_en = models.CharField(max_length=150)
    name_bn = models.CharField(max_length=150, blank=True)
    summary_en = models.CharField(max_length=240, blank=True)
    summary_bn = models.CharField(max_length=240, blank=True)
    description_en = models.TextField(blank=True)
    description_bn = models.TextField(blank=True)
    base_price_paisa = models.PositiveBigIntegerField(
        help_text="Price in paisa before option adjustments (৳1 = 100 paisa)")
    price_is_starting = models.BooleanField(
        default=False, help_text="Show as 'from' price (custom and negotiated items)")
    lead_time_en = models.CharField(max_length=120, blank=True)
    lead_time_bn = models.CharField(max_length=120, blank=True)
    availability_note_en = models.CharField(max_length=200, blank=True)
    availability_note_bn = models.CharField(max_length=200, blank=True)
    requires_measurements = models.BooleanField(default=False)
    is_listed = models.BooleanField(
        default=False, help_text="Admin controls availability manually; variant stock comes later")
    is_featured = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["sort_order", "name_en"]

    def __str__(self):
        return self.name_en

    def get_absolute_url(self):
        return reverse("ferry:product_detail", args=[self.slug])

    @property
    def primary_image(self):
        images = list(self.images.all())
        return images[0] if images else None


class ProductImage(TranslatedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="ferry/")
    alt_en = models.CharField("image description (English)", max_length=200)
    alt_bn = models.CharField("image description (Bangla)", max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return f"{self.product} image {self.sort_order}"


class OptionGroup(TranslatedModel):
    class Kind(models.TextChoices):
        SIZE = "size", _("Size")
        COLOUR = "colour", _("Colour")
        FABRIC = "fabric", _("Fabric")
        STITCHING = "stitching", _("Stitching")

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="option_groups")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    name_en = models.CharField(max_length=80)
    name_bn = models.CharField(max_length=80, blank=True)
    is_required = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["product", "kind"], name="one_option_group_per_kind"),
        ]

    def __str__(self):
        return f"{self.product}: {self.name_en}"


class OptionValue(TranslatedModel):
    group = models.ForeignKey(OptionGroup, on_delete=models.CASCADE, related_name="values")
    label_en = models.CharField(max_length=80)
    label_bn = models.CharField(max_length=80, blank=True)
    price_delta_paisa = models.BigIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return self.label_en


class MeasurementField(TranslatedModel):
    """Garment measurements collected only for products that need them, with labelled units."""

    class Unit(models.TextChoices):
        INCH = "in", _("inches")
        CM = "cm", _("centimetres")

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="measurement_fields")
    label_en = models.CharField(max_length=80)
    label_bn = models.CharField(max_length=80, blank=True)
    unit = models.CharField(max_length=2, choices=Unit.choices, default=Unit.INCH)
    is_required = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return f"{self.product}: {self.label_en} ({self.unit})"


# --- delivery ----------------------------------------------------------------------------------

class DeliveryZone(TranslatedModel):
    """Default delivery fee by area. A quote may override it for an order (volume, distance)."""

    name_en = models.CharField(_("area (English)"), max_length=100)
    name_bn = models.CharField(_("area (Bangla)"), max_length=100, blank=True)
    fee_paisa = models.PositiveBigIntegerField(_("delivery fee (paisa)"),
                                               help_text=_("৳1 = 100 paisa"))
    note_en = models.CharField(_("note (English)"), max_length=120, blank=True,
                               help_text=_("e.g. Usually 2–3 days"))
    note_bn = models.CharField(_("note (Bangla)"), max_length=120, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name_en"]
        verbose_name = _("delivery area")
        verbose_name_plural = _("delivery areas")

    def __str__(self):
        return self.name_en


# --- cart --------------------------------------------------------------------------------------

class Cart(models.Model):
    """A guest's cart is found through a random token kept in their session; a signed-in
    customer's cart belongs to their account. Signing in merges the guest cart into it."""

    user = models.OneToOneField("accounts.User", null=True, blank=True,
                                on_delete=models.CASCADE, related_name="ferry_cart")
    token = models.UUIDField(unique=True, null=True, blank=True, editable=False)
    delivery_zone = models.ForeignKey(DeliveryZone, null=True, blank=True,
                                      on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        constraints = [
            models.CheckConstraint(name="cart_has_owner",
                                   condition=models.Q(user__isnull=False)
                                   | models.Q(token__isnull=False)),
        ]

    def __str__(self):
        return f"Cart {self.pk} ({self.user_id or 'guest'})"


class CartLine(models.Model):
    MAX_QUANTITY = 10

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="+")
    options = models.ManyToManyField(OptionValue, blank=True, related_name="+")
    # Sorted option value ids ("3,7"), so the same product + options is one line.
    options_key = models.CharField(max_length=200, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["cart", "product", "options_key"],
                                    name="one_cart_line_per_variant"),
            models.CheckConstraint(name="cart_quantity_1_to_10",
                                   condition=models.Q(quantity__gte=1, quantity__lte=10)),
        ]

    def __str__(self):
        return f"{self.product} x {self.quantity}"


# --- requests (typed detail of workflow.WorkRequest) -----------------------------------------

class FerryRequest(models.Model):
    """A saved Ferry cart or custom request with its own reference (FR-2026-00001) and private
    chat. Sharing a cart on WhatsApp or Messenger creates one; it is not a confirmed order."""

    class Channel(models.TextChoices):
        WEBSITE = "website", _("Website")
        WHATSAPP = "whatsapp", _("WhatsApp")
        MESSENGER = "messenger", _("Messenger")

    request = models.OneToOneField("workflow.WorkRequest", on_delete=models.CASCADE,
                                   primary_key=True, related_name="ferryrequest")
    channel = models.CharField(max_length=10, choices=Channel.choices)
    delivery_zone = models.ForeignKey(DeliveryZone, null=True, blank=True,
                                      on_delete=models.SET_NULL, related_name="+")
    delivery_area_en = models.CharField(max_length=100, blank=True)
    delivery_area_bn = models.CharField(max_length=100, blank=True)
    subtotal_paisa = models.PositiveBigIntegerField()
    delivery_fee_paisa = models.PositiveBigIntegerField(default=0)
    total_paisa = models.PositiveBigIntegerField()
    # True when a line is a "from" price (custom or negotiated): Mimy confirms it in a quote.
    has_estimates = models.BooleanField(default=False)
    # Website requests: what the customer told us (private, never in a shared summary).
    notes = models.TextField(max_length=2000, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(name="ferry_request_total_adds_up",
                                   condition=models.Q(total_paisa=models.F("subtotal_paisa")
                                                      + models.F("delivery_fee_paisa"))),
        ]

    def __str__(self):
        return f"Ferry request {self.request.reference}"

    def t(self, field):
        from apps.core.translation import translated

        return translated(self, field)


class FerryRequestLine(TranslatedModel):
    """Snapshot of what the customer chose, so later catalogue edits never change it."""

    ferry_request = models.ForeignKey(FerryRequest, on_delete=models.CASCADE,
                                      related_name="lines")
    product = models.ForeignKey(Product, null=True, on_delete=models.SET_NULL, related_name="+")
    product_name_en = models.CharField(max_length=150)
    product_name_bn = models.CharField(max_length=150, blank=True)
    options_en = models.CharField(max_length=300, blank=True)
    options_bn = models.CharField(max_length=300, blank=True)
    option_value_ids = models.JSONField(default=list, blank=True)
    quantity = models.PositiveSmallIntegerField()
    unit_price_paisa = models.PositiveBigIntegerField()
    line_total_paisa = models.PositiveBigIntegerField()
    price_is_starting = models.BooleanField(default=False)
    requires_measurements = models.BooleanField(default=False)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(name="ferry_line_total_is_qty_times_price",
                                   condition=models.Q(line_total_paisa=models.F("quantity")
                                                      * models.F("unit_price_paisa"))),
        ]

    def __str__(self):
        return f"{self.product_name_en} x {self.quantity}"


class Measurement(models.Model):
    """A garment measurement for one requested item. Private: shown only to the customer and
    staff, never in a WhatsApp / Messenger summary or an email."""

    line = models.ForeignKey(FerryRequestLine, on_delete=models.CASCADE,
                             related_name="measurements")
    field = models.ForeignKey(MeasurementField, null=True, on_delete=models.SET_NULL,
                              related_name="+")
    label_en = models.CharField(max_length=80)
    label_bn = models.CharField(max_length=80, blank=True)
    unit = models.CharField(max_length=2, choices=MeasurementField.Unit.choices)
    value = models.DecimalField(max_digits=5, decimal_places=1)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(name="measurement_positive", condition=Q(value__gt=0)),
        ]

    def __str__(self):
        return f"{self.label_en}: {self.value} {self.unit}"

    def t(self, field):
        from apps.core.translation import translated

        return translated(self, field)


# --- orders ------------------------------------------------------------------------------------

class FerryOrder(models.Model):
    """A placed order: from website checkout (priced from the catalogue) or from an accepted
    custom quote. It shares the request's FR reference and chat.

    Commercial, payment and fulfilment status are kept separate. An order can be placed and
    invoiced while it waits for payment; production, packing and dispatch are released only
    once the required payment is verified (payments phase).
    """

    class Status(models.TextChoices):
        PLACED = "placed", _("Order placed")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    class PaymentStatus(models.TextChoices):
        AWAITING = "awaiting", _("Payment required")
        ADVANCE_PAID = "advance", _("Advance received")
        PAID = "paid", _("Paid in full")

    class Fulfilment(models.TextChoices):
        WAITING = "waiting", _("Not started yet")
        IN_PRODUCTION = "production", _("Being made")
        PACKED = "packed", _("Packed")
        DISPATCHED = "dispatched", _("On its way")
        DELIVERED = "delivered", _("Delivered")

    class BalanceDue(models.TextChoices):
        NONE = "none", _("Nothing more to pay")
        ON_DELIVERY = "delivery", _("On delivery")
        BEFORE_DISPATCH = "dispatch", _("Before dispatch")

    # Amendments are allowed only before the parcel leaves.
    AMENDABLE_FULFILMENT = (Fulfilment.WAITING, Fulfilment.IN_PRODUCTION, Fulfilment.PACKED)

    request = models.OneToOneField("workflow.WorkRequest", on_delete=models.CASCADE,
                                   primary_key=True, related_name="ferryorder")
    quote = models.ForeignKey("billing.Quote", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", help_text="The agreed revision, if quoted")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLACED,
                              db_index=True)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices,
                                      default=PaymentStatus.AWAITING, db_index=True)
    fulfilment_status = models.CharField(max_length=12, choices=Fulfilment.choices,
                                         default=Fulfilment.WAITING, db_index=True)

    # Money (paisa). total = items - discount + delivery; upfront + balance = total.
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    advance_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    rounding = models.CharField(max_length=20, default="up_to_whole_taka", editable=False)
    items_paisa = models.PositiveBigIntegerField()
    discount_paisa = models.PositiveBigIntegerField(default=0)
    delivery_fee_paisa = models.PositiveBigIntegerField(default=0)
    total_paisa = models.PositiveBigIntegerField()
    upfront_paisa = models.PositiveBigIntegerField()
    balance_paisa = models.PositiveBigIntegerField(default=0)
    balance_due = models.CharField(max_length=10, choices=BalanceDue.choices,
                                   default=BalanceDue.NONE)
    lead_time = models.CharField(max_length=120, blank=True)

    # Delivery (private: never in a shared summary)
    recipient_name = models.CharField(max_length=150)
    recipient_phone = models.CharField(max_length=30)
    address = models.TextField(max_length=500)
    district = models.CharField(max_length=100)
    delivery_notes = models.CharField(max_length=300, blank=True)
    delivery_zone = models.ForeignKey(DeliveryZone, null=True, blank=True,
                                      on_delete=models.SET_NULL, related_name="+")
    delivery_area_en = models.CharField(max_length=100, blank=True)
    delivery_area_bn = models.CharField(max_length=100, blank=True)

    # Shipment (entered by staff; a courier integration may come later)
    carrier = models.CharField(max_length=80, blank=True)
    tracking_number = models.CharField(max_length=80, blank=True)
    tracking_url = models.URLField(blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    placed_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField(max_length=500, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-placed_at"]
        constraints = [
            models.CheckConstraint(name="order_total_adds_up",
                                   condition=Q(total_paisa=F("items_paisa") - F("discount_paisa")
                                               + F("delivery_fee_paisa"))),
            models.CheckConstraint(name="order_upfront_plus_balance_is_total",
                                   condition=Q(total_paisa=F("upfront_paisa")
                                               + F("balance_paisa"))),
            models.CheckConstraint(name="order_discount_within_items",
                                   condition=Q(discount_paisa__lte=F("items_paisa"))),
            models.CheckConstraint(name="order_cod_advance_25_to_50",
                                   condition=~Q(payment_method="cod")
                                   | Q(advance_percent__gte=25, advance_percent__lte=50)),
            models.CheckConstraint(name="order_payment_method_valid",
                                   condition=Q(payment_method__in=["bkash", "cod"])),
        ]

    def __str__(self):
        return f"Order {self.request.reference}"

    def t(self, field):
        from apps.core.translation import translated

        return translated(self, field)

    @property
    def is_cancelled(self) -> bool:
        return self.status == self.Status.CANCELLED

    @property
    def can_amend(self) -> bool:
        return (self.status == self.Status.PLACED
                and self.fulfilment_status in self.AMENDABLE_FULFILMENT)

    # --- money received (apps.payments) -----------------------------------------------------
    @property
    def verified_paisa(self) -> int:
        """Verified payments counted towards this order."""
        from django.db.models import Sum

        from apps.payments.models import Allocation

        return (Allocation.objects.filter(obligation__order=self, payment__status="verified")
                .aggregate(total=Sum("amount_paisa"))["total"] or 0)

    @property
    def refunded_paisa(self) -> int:
        from django.db.models import Sum

        return self.refunds.aggregate(total=Sum("amount_paisa"))["total"] or 0

    @property
    def outstanding_paisa(self) -> int:
        return max(self.total_paisa - self.verified_paisa, 0)

    @property
    def advance_covered(self) -> bool:
        """The payment required before production, packing or dispatch is verified."""
        return self.verified_paisa >= self.upfront_paisa

    @property
    def can_dispatch_payment(self) -> bool:
        if self.balance_due == self.BalanceDue.BEFORE_DISPATCH:
            return self.verified_paisa >= self.total_paisa
        return self.advance_covered

    @property
    def current_invoice(self):
        return self.invoices.filter(status="issued").order_by("-issued_at").first()


class FerryOrderLine(TranslatedModel):
    """Snapshot of an agreed item (the delivery fee is kept on the order)."""

    order = models.ForeignKey(FerryOrder, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(max_length=10, default="garment")  # garment | other
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    description_en = models.CharField(max_length=200)
    description_bn = models.CharField(max_length=200, blank=True)
    options_en = models.CharField(max_length=300, blank=True)
    options_bn = models.CharField(max_length=300, blank=True)
    quantity = models.PositiveSmallIntegerField()
    unit_price_paisa = models.PositiveBigIntegerField()
    amount_paisa = models.PositiveBigIntegerField()
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]
        constraints = [
            models.CheckConstraint(name="order_line_amount_is_qty_times_price",
                                   condition=Q(amount_paisa=F("quantity")
                                               * F("unit_price_paisa"))),
            models.CheckConstraint(name="order_line_quantity_positive",
                                   condition=Q(quantity__gte=1)),
        ]

    def __str__(self):
        return f"{self.description_en} x {self.quantity}"
