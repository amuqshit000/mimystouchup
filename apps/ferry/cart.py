"""The Ferry cart. Guests can build one; it survives sign-in and follows the account across
devices. Prices are always worked out from the current catalogue, and anything that is no
longer listed or available is flagged and left out of the totals."""

import uuid
from dataclasses import dataclass, field

from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from apps.core.translation import translated

from .models import Cart, CartLine, DeliveryZone, OptionValue, Product

SESSION_KEY = "ferry_cart"
MAX_LINES = 20


class CartError(Exception):
    pass


# --- finding the cart -------------------------------------------------------------------------

def get_cart(request, *, create: bool = False) -> Cart | None:
    user = request.user
    if user.is_authenticated:
        cart = Cart.objects.filter(user=user).first()
        if cart is None and create:
            try:
                with transaction.atomic():
                    cart = Cart.objects.create(user=user)
            except IntegrityError:  # created by a parallel request
                cart = Cart.objects.get(user=user)
        return cart
    token = request.session.get(SESSION_KEY)
    cart = Cart.objects.filter(token=token, user__isnull=True).first() if token else None
    if cart is None and create:
        cart = Cart.objects.create(token=uuid.uuid4())
        request.session[SESSION_KEY] = str(cart.token)
    return cart


def merge_guest_cart(request, user) -> None:
    """On sign-in: move the guest cart's lines into the account's cart."""
    token = request.session.pop(SESSION_KEY, None)
    if not token:
        return
    with transaction.atomic():
        guest = (Cart.objects.select_for_update().filter(token=token, user__isnull=True)
                 .first())
        if guest is None:
            return
        own = Cart.objects.select_for_update().filter(user=user).first()
        if own is None:
            guest.user, guest.token = user, None
            guest.save(update_fields=["user", "token", "updated_at"])
            return
        for line in guest.lines.prefetch_related("options"):
            existing = own.lines.filter(product=line.product_id,
                                        options_key=line.options_key).first()
            if existing:
                existing.quantity = min(existing.quantity + line.quantity,
                                        CartLine.MAX_QUANTITY)
                existing.save(update_fields=["quantity"])
            elif own.lines.count() < MAX_LINES:
                values = list(line.options.all())
                line.pk, line.cart = None, own
                line.save()
                line.options.set(values)
        if own.delivery_zone_id is None and guest.delivery_zone_id:
            own.delivery_zone_id = guest.delivery_zone_id
        own.save(update_fields=["delivery_zone", "updated_at"])
        guest.delete()


# --- choosing options -------------------------------------------------------------------------

def options_key(values) -> str:
    return ",".join(str(pk) for pk in sorted(v.pk for v in values))


def validate_selection(product: Product, chosen: dict[int, str]) -> tuple[list, dict]:
    """chosen maps option group id -> submitted value id. Returns (values, errors by group id).
    Only values that belong to this product's group and are available are accepted."""
    values, errors = [], {}
    for group in product.option_groups.all():
        available = {str(v.pk): v for v in group.values.all() if v.is_available}
        raw = chosen.get(group.pk, "")
        if not raw and len(available) == 1 and group.is_required:
            raw = next(iter(available))  # only one choice: no need to ask
        if raw:
            if raw not in available:
                errors[group.pk] = _("That choice isn't available. Please choose another.")
            else:
                values.append(available[raw])
        elif group.is_required:
            errors[group.pk] = _("Please choose a %(option)s.") % {
                "option": translated(group, "name").lower()}
    return values, errors


def add_to_cart(cart: Cart, product: Product, values: list[OptionValue], quantity: int):
    quantity = max(1, min(int(quantity), CartLine.MAX_QUANTITY))
    key = options_key(values)
    with transaction.atomic():
        Cart.objects.select_for_update().filter(pk=cart.pk).first()
        line = cart.lines.filter(product=product, options_key=key).first()
        if line:
            line.quantity = min(line.quantity + quantity, CartLine.MAX_QUANTITY)
            line.save(update_fields=["quantity"])
        else:
            if cart.lines.count() >= MAX_LINES:
                raise CartError(_("Your cart is full. Please remove something first."))
            line = CartLine.objects.create(cart=cart, product=product, options_key=key,
                                           quantity=quantity)
            line.options.set(values)
        Cart.objects.filter(pk=cart.pk).update(updated_at=line.added_at)
    return line


def set_quantity(cart: Cart, line_id: int, quantity: int) -> None:
    line = cart.lines.filter(pk=line_id).first()
    if line is None:
        return
    if quantity <= 0:
        line.delete()
    else:
        line.quantity = min(quantity, CartLine.MAX_QUANTITY)
        line.save(update_fields=["quantity"])


def set_zone(cart: Cart, zone_id) -> bool:
    zone = DeliveryZone.objects.filter(pk=zone_id, is_active=True).first() if zone_id else None
    if zone is None:
        return False
    cart.delivery_zone = zone
    cart.save(update_fields=["delivery_zone", "updated_at"])
    return True


# --- pricing ----------------------------------------------------------------------------------

def options_label(values, language: str) -> str:
    parts = [f"{translated(v.group, 'name', language)}: {translated(v, 'label', language)}"
             for v in sorted(values, key=lambda v: (v.group.sort_order, v.group.pk))]
    return " · ".join(parts)


@dataclass
class PricedLine:
    line: CartLine
    product: Product
    values: list
    unit_price_paisa: int
    problem: str = ""

    @property
    def total_paisa(self) -> int:
        return self.unit_price_paisa * self.line.quantity

    def options_label(self, language: str) -> str:
        return options_label(self.values, language)


@dataclass
class PricedCart:
    cart: Cart | None
    lines: list[PricedLine] = field(default_factory=list)
    zone: DeliveryZone | None = None

    @property
    def ok_lines(self) -> list[PricedLine]:
        return [p for p in self.lines if not p.problem]

    @property
    def has_problems(self) -> bool:
        return any(p.problem for p in self.lines)

    @property
    def count(self) -> int:
        return sum(p.line.quantity for p in self.ok_lines)

    @property
    def subtotal_paisa(self) -> int:
        return sum(p.total_paisa for p in self.ok_lines)

    @property
    def delivery_fee_paisa(self) -> int:
        return self.zone.fee_paisa if self.zone and self.ok_lines else 0

    @property
    def total_paisa(self) -> int:
        return self.subtotal_paisa + self.delivery_fee_paisa

    @property
    def has_estimates(self) -> bool:
        return any(p.product.price_is_starting for p in self.ok_lines)

    @property
    def needs_measurements(self) -> bool:
        return any(p.product.requires_measurements for p in self.ok_lines)


def price_cart(cart: Cart | None) -> PricedCart:
    if cart is None:
        return PricedCart(cart=None)
    lines = (cart.lines.select_related("product")
             .prefetch_related("options__group", "product__option_groups__values",
                               "product__images"))
    priced = []
    for line in lines:
        product = line.product
        values = list(line.options.all())
        problem = ""
        if not product.is_listed:
            problem = _("This item is no longer available.")
        else:
            groups = {g.pk: g for g in product.option_groups.all()}
            available = {v.pk for g in groups.values() for v in g.values.all() if v.is_available}
            chosen_groups = {v.group_id for v in values}
            if any(v.pk not in available for v in values):
                problem = _("A choice you made is no longer available. Please remove this "
                            "item and add it again.")
            elif any(g.is_required and g.pk not in chosen_groups for g in groups.values()):
                problem = _("New options were added to this item. Please remove it and add "
                            "it again.")
        unit = max(product.base_price_paisa + sum(v.price_delta_paisa for v in values), 0)
        priced.append(PricedLine(line=line, product=product, values=values,
                                 unit_price_paisa=unit, problem=str(problem) if problem else ""))
    zone = cart.delivery_zone if cart.delivery_zone and cart.delivery_zone.is_active else None
    return PricedCart(cart=cart, lines=priced, zone=zone)


def cart_count(request) -> int:
    cart = get_cart(request)
    return price_cart(cart).count if cart else 0
