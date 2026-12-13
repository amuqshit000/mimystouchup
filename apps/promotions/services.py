"""Checking and using discount codes. `evaluate` explains to the customer why a code can't be
used; `redeem` re-checks it with the code row locked, so limits hold when two customers use the
last redemption at the same moment."""

import re
from dataclasses import dataclass

from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.money import PAISA_PER_TAKA, format_bdt, percent_of
from apps.core.translation import current_language

from .models import DiscountCode, Redemption

CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,19}$")


class DiscountError(Exception):
    pass


@dataclass(frozen=True)
class Offer:
    code: DiscountCode
    discount_paisa: int

    @property
    def label(self) -> str:
        return self.code.code


def normalise(value: str) -> str:
    return re.sub(r"\s+", "", value or "").upper()


def discount_for(code: DiscountCode, items_paisa: int) -> int:
    """What the code takes off this item price, in whole taka, never more than the items."""
    if code.kind == DiscountCode.Kind.PERCENT:
        amount = percent_of(items_paisa, code.percent)
        amount -= amount % PAISA_PER_TAKA  # round down to whole taka
        if code.max_discount_paisa:
            amount = min(amount, code.max_discount_paisa)
    else:
        amount = code.amount_paisa or 0
    return max(min(amount, items_paisa), 0)


def _check(code: DiscountCode, *, user, items_paisa: int, today) -> None:
    if not code.is_active:
        raise DiscountError(_("This code isn't valid any more."))
    if code.starts_on and today < code.starts_on:
        raise DiscountError(_("This code can't be used yet."))
    if code.ends_on and today > code.ends_on:
        raise DiscountError(_("This code has expired."))
    used = code.redemptions.filter(released_at__isnull=True)
    if code.max_redemptions is not None and used.count() >= code.max_redemptions:
        raise DiscountError(_("This code has been fully used."))
    if used.filter(customer=user).count() >= code.max_per_customer:
        raise DiscountError(_("You've already used this code."))
    if code.eligibility == DiscountCode.Eligibility.FIRST_ORDER:
        from apps.ferry.models import FerryOrder

        if FerryOrder.objects.filter(request__customer=user).exclude(
                status=FerryOrder.Status.CANCELLED).exists():
            raise DiscountError(_("This code is for a first order only."))
    if (code.eligibility == DiscountCode.Eligibility.LISTED
            and not code.customers.filter(pk=user.pk).exists()):
        raise DiscountError(_("This code isn't available for your account."))
    if items_paisa < code.min_items_paisa:
        raise DiscountError(_("This code needs items worth at least %(amount)s.") % {
            "amount": format_bdt(code.min_items_paisa, current_language())})


def evaluate(value: str, *, user, items_paisa: int, lock: bool = False) -> Offer:
    """The discount this customer gets with this code now. Raises DiscountError."""
    value = normalise(value)
    if not CODE_RE.match(value):
        raise DiscountError(_("We couldn't find that code. Please check it and try again."))
    queryset = DiscountCode.objects.select_for_update() if lock else DiscountCode.objects
    code = queryset.filter(code=value).first()
    if code is None:
        raise DiscountError(_("We couldn't find that code. Please check it and try again."))
    _check(code, user=user, items_paisa=items_paisa, today=timezone.localdate())
    amount = discount_for(code, items_paisa)
    if amount <= 0:
        raise DiscountError(_("This code doesn't take anything off these items."))
    return Offer(code=code, discount_paisa=amount)


def redeem(offer: Offer, *, order, user) -> Redemption:
    """Record the use (call inside the order's transaction, after evaluate(lock=True))."""
    return Redemption.objects.create(code=offer.code, order=order, customer=user,
                                     discount_paisa=offer.discount_paisa)


def release_for_order(order) -> None:
    """A cancelled order gives its code use back."""
    Redemption.objects.filter(order=order, released_at__isnull=True).update(
        released_at=timezone.now())
