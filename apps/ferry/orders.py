"""Ferry orders: website checkout, orders from accepted custom quotes, agreed changes
(amendments) and cancellation.

Every command locks the request (and the cart, for checkout) inside one transaction, records
history, chat updates, emails and audit entries with the change, and is safe to retry: the same
checkout submission places one order, and accepting the same revision twice does nothing.
"""

from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, override

from apps.audit.models import AuditEvent
from apps.billing.models import COD_ADVANCE_RANGE, LineKind, PaymentMethod
from apps.core.models import Business
from apps.core.money import PAISA_PER_TAKA, format_bdt
from apps.notifications.outbox import customer_link, queue_email, staff_recipients
from apps.workflow.models import RequestKind, RequestStatus, WorkRequest
from apps.workflow.services import add_system_message, create_request, lock_request, transition

from .cart import PricedCart, price_cart
from .models import Cart, FerryOrder, FerryOrderLine

S = RequestStatus


def build_obligations(order):
    from apps.payments.services import build_obligations as build

    build(order)


def close_obligations(order):
    from apps.payments.services import close_obligations as close

    close(order)


def received_paisa(order) -> int:
    from apps.payments.services import received_paisa as received

    return received(order)


class OrderError(Exception):
    pass


class CartChanged(OrderError):
    pass


class CodeRejected(OrderError):
    """The discount code can't be used (expired, used up...): back to the checkout form."""


# --- payment plan ------------------------------------------------------------------------------

@dataclass(frozen=True)
class PaymentPlan:
    method: str
    advance_percent: int | None
    items_paisa: int  # before discount
    discount_paisa: int
    delivery_fee_paisa: int
    upfront_paisa: int
    balance_paisa: int
    balance_due: str

    @property
    def total_paisa(self) -> int:
        return self.items_paisa - self.discount_paisa + self.delivery_fee_paisa

    @property
    def is_full_prepayment(self) -> bool:
        return self.balance_paisa == 0


def _ceil_to_taka(paisa_times_percent: int) -> int:
    """(amount * percent / 100) rounded up to a whole taka, in paisa."""
    per_taka = 100 * PAISA_PER_TAKA
    return -(-paisa_times_percent // per_taka) * PAISA_PER_TAKA


def payment_plan(*, items_paisa: int, discount_paisa: int, delivery_fee_paisa: int,
                 method: str, advance_percent: int | None) -> PaymentPlan:
    """What is paid upfront and what is left.

    Cash on delivery: advance_percent (25-50) of the item price after any discount, rounded up
    to a whole taka, plus the delivery fee, upfront; the rest is collected on delivery.
    ৳2,000 at 30% with ৳120 delivery: ৳720 upfront, ৳1,400 on delivery.

    bKash: the full total upfront, or (custom quotes) an advance with the balance due before
    dispatch.
    """
    if discount_paisa > items_paisa:
        raise OrderError("The discount is larger than the item price.")
    garments = items_paisa - discount_paisa
    total = garments + delivery_fee_paisa
    if method == PaymentMethod.COD:
        low, high = COD_ADVANCE_RANGE
        if advance_percent is None or not low <= advance_percent <= high:
            raise OrderError(f"Cash on delivery needs an advance of {low}-{high}%.")
        upfront = min(_ceil_to_taka(garments * advance_percent) + delivery_fee_paisa, total)
        due = FerryOrder.BalanceDue.ON_DELIVERY
    elif method == PaymentMethod.BKASH:
        if advance_percent is None or advance_percent >= 100:
            advance_percent, upfront = None, total
        else:
            if advance_percent < 1:
                raise OrderError("The advance must be at least 1%.")
            upfront = min(_ceil_to_taka(garments * advance_percent) + delivery_fee_paisa, total)
        due = FerryOrder.BalanceDue.BEFORE_DISPATCH
    else:
        raise OrderError(f"Unknown payment method {method!r}")
    balance = total - upfront
    if balance == 0:
        due = FerryOrder.BalanceDue.NONE
    return PaymentPlan(method=method, advance_percent=advance_percent, items_paisa=items_paisa,
                       discount_paisa=discount_paisa, delivery_fee_paisa=delivery_fee_paisa,
                       upfront_paisa=upfront, balance_paisa=balance, balance_due=due)


def payment_terms(plan, language: str) -> str:
    """One line for the invoice and emails, in the given language. `plan` is a PaymentPlan or
    a FerryOrder (same field names)."""
    method = plan.method if isinstance(plan, PaymentPlan) else plan.payment_method
    with override(language):
        upfront = format_bdt(plan.upfront_paisa, language)
        balance = format_bdt(plan.balance_paisa, language)
        if plan.balance_paisa == 0:
            return _("bKash: %(upfront)s in full before we start") % {"upfront": upfront}
        if method == PaymentMethod.COD:
            return _("Cash on delivery: %(upfront)s upfront by bKash, %(balance)s on delivery") \
                % {"upfront": upfront, "balance": balance}
        return _("bKash: %(upfront)s advance, %(balance)s before dispatch") % {
            "upfront": upfront, "balance": balance}


# --- checkout ----------------------------------------------------------------------------------

@dataclass
class DeliveryDetails:
    recipient_name: str
    recipient_phone: str  # E.164
    address: str
    district: str
    delivery_notes: str = ""

    @classmethod
    def from_cleaned(cls, data: dict) -> "DeliveryDetails":
        phone = data["recipient_phone"]
        return cls(recipient_name=data["recipient_name"].strip(),
                   recipient_phone=getattr(phone, "as_e164", str(phone)),
                   address=data["address"].strip(), district=data["district"].strip(),
                   delivery_notes=(data.get("delivery_notes") or "").strip())

    def as_dict(self) -> dict:
        return {"recipient_name": self.recipient_name, "recipient_phone": self.recipient_phone,
                "address": self.address, "district": self.district,
                "delivery_notes": self.delivery_notes}


def checkout_blockers(priced: PricedCart, business: Business | None) -> list[str]:
    """Why this cart can't be checked out directly (empty list: it can)."""
    if business is None or not business.checkout_enabled:
        return [str(gettext_lazy("Ordering on the website isn't open yet. Send your cart on "
                                 "WhatsApp or Messenger instead."))]
    reasons = []
    if not priced.ok_lines:
        reasons.append(str(gettext_lazy("Your cart is empty.")))
    if priced.has_problems:
        reasons.append(str(gettext_lazy(
            "Please remove the items that are no longer available first.")))
    if priced.zone is None:
        reasons.append(str(gettext_lazy("Please choose your delivery area first.")))
    if priced.has_estimates or priced.needs_measurements:
        reasons.append(str(gettext_lazy(
            "Some items are made to measure or have a starting price, so Ferry needs to "
            "confirm the price first. Ask for a quote instead.")))
    return reasons


def latest_delivery_details(user) -> dict:
    """Prefill the address form from the customer's last order."""
    last = (FerryOrder.objects.filter(request__customer=user).order_by("-placed_at")
            .values("recipient_name", "recipient_phone", "address", "district").first())
    return last or {}


def _order_fields(details: DeliveryDetails, plan: PaymentPlan, zone, area_en, area_bn,
                  lead_time="") -> dict:
    return {
        **details.as_dict(), "payment_method": plan.method,
        "advance_percent": plan.advance_percent, "items_paisa": plan.items_paisa,
        "discount_paisa": plan.discount_paisa, "delivery_fee_paisa": plan.delivery_fee_paisa,
        "total_paisa": plan.total_paisa, "upfront_paisa": plan.upfront_paisa,
        "balance_paisa": plan.balance_paisa, "balance_due": plan.balance_due,
        "delivery_zone": zone, "delivery_area_en": area_en, "delivery_area_bn": area_bn,
        "lead_time": lead_time,
    }


def _notify_placed(request: WorkRequest, order: FerryOrder, invoice, *, amended=False) -> None:
    customer = request.customer
    queue_email(f"invoice:{invoice.pk}", customer, "order_placed", {
        "brand": "ferry", "reference": request.reference, "invoice": invoice.reference,
        "amended": amended, "total_paisa": order.total_paisa,
        "upfront_paisa": order.upfront_paisa, "balance_paisa": order.balance_paisa,
        "payment_method": order.payment_method, "balance_due": order.balance_due,
        "action_url": customer_link(customer, request, "#order")})
    for staff in staff_recipients():
        queue_email(f"staff-order:{invoice.pk}", staff, "staff_request_update", {
            "reference": request.reference, "event": "amended" if amended else "ordered",
            "customer_name": customer.get_full_name(), "total_paisa": order.total_paisa,
            "action_url": request.get_staff_url()})


def _placed_message(request: WorkRequest, order: FerryOrder, invoice) -> str:
    language = request.language
    with override(language):
        return _("Thank you! Your order %(ref)s is placed and invoice %(invoice)s has been "
                 "issued. Payment: %(terms)s. Your order page shows how to pay by bKash; "
                 "nothing is made or packed until the payment is checked.") % {
            "ref": request.reference, "invoice": invoice.reference,
            "terms": payment_terms(order, language)}


def place_order(*, user, details: DeliveryDetails, payment_method: str, submission_key,
                language: str, expected_signature=None, discount_code: str = "",
                expected_discount_paisa: int | None = None, http_request=None):
    """Checkout: turn the customer's cart into a placed order with an invoice.
    Returns (work_request, created). Raises OrderError / CartChanged / CodeRejected."""
    from apps.billing.invoices import issue_for_order
    from apps.promotions.services import DiscountError, evaluate, redeem

    from .requests import cart_signature, snapshot_request

    business = Business.ferry()
    if payment_method not in PaymentMethod.values:
        raise OrderError(_("Choose how you'd like to pay."))
    with transaction.atomic():
        cart = Cart.objects.select_for_update().filter(user=user).first()
        existing = WorkRequest.objects.filter(customer=user, submission_key=submission_key).first()
        if existing:
            return existing, False  # double click or retry: the order is already placed
        priced = price_cart(cart)
        blockers = checkout_blockers(priced, business)
        if blockers:
            raise OrderError(blockers[0])
        if expected_signature and str(cart_signature(priced, user)) != str(expected_signature):
            raise CartChanged(_("Your cart changed since you reviewed it. Please check the "
                                "order again."))
        offer = None
        if discount_code:
            try:
                offer = evaluate(discount_code, user=user, items_paisa=priced.subtotal_paisa,
                                 lock=True)
            except DiscountError as exc:
                raise CodeRejected(str(exc)) from exc
        discount = offer.discount_paisa if offer else 0
        if expected_discount_paisa is not None and discount != expected_discount_paisa:
            raise CartChanged(_("The discount changed since you reviewed your order. Please "
                                "check the order again."))
        plan = payment_plan(
            items_paisa=priced.subtotal_paisa, discount_paisa=discount,
            delivery_fee_paisa=priced.delivery_fee_paisa, method=payment_method,
            advance_percent=(business.cod_advance_percent
                             if payment_method == PaymentMethod.COD else None))
        zone = priced.zone
        state = {}

        def build(request):
            snapshot_request(request, priced, channel="website")
            order = FerryOrder.objects.create(
                request=request, **_order_fields(details, plan, zone, zone.name_en,
                                                 zone.name_bn))
            FerryOrderLine.objects.bulk_create([
                FerryOrderLine(order=order, product=p.product,
                               description_en=p.product.name_en,
                               description_bn=p.product.name_bn,
                               options_en=p.options_label("en"), options_bn=p.options_label("bn"),
                               quantity=p.line.quantity, unit_price_paisa=p.unit_price_paisa,
                               amount_paisa=p.total_paisa, sort_order=n)
                for n, p in enumerate(priced.ok_lines)])
            state["order"] = order

        def after(request):
            order = state["order"]
            if offer:
                redeem(offer, order=order, user=user)
            build_obligations(order)
            invoice = issue_for_order(order)
            transition(request, S.CONFIRMED, actor=user, note="order placed at checkout",
                       system_message=_placed_message(request, order, invoice))
            cart.lines.all().delete()
            _notify_placed(request, order, invoice)
            AuditEvent.record(http_request, "order.placed", order, before={}, after={
                "reference": request.reference, "total_paisa": order.total_paisa,
                "payment_method": order.payment_method, "upfront_paisa": order.upfront_paisa,
                "discount_code": offer.code.code if offer else "",
                "discount_paisa": order.discount_paisa})

        return create_request(kind=RequestKind.FERRY, business=business, customer=user,
                              submission_key=submission_key, language=language,
                              build_detail=build, on_created=after)


# --- orders from custom quotes -----------------------------------------------------------------

def quote_plan(quote) -> PaymentPlan:
    lines = list(quote.lines.all())
    items = sum(line.amount_paisa for line in lines if line.kind != LineKind.DELIVERY)
    delivery = sum(line.amount_paisa for line in lines if line.kind == LineKind.DELIVERY)
    return payment_plan(items_paisa=items, discount_paisa=quote.discount_paisa,
                        delivery_fee_paisa=delivery, method=quote.payment_method,
                        advance_percent=quote.advance_percent)


def _order_lines_from_quote(order, quote) -> None:
    FerryOrderLine.objects.bulk_create([
        FerryOrderLine(order=order, kind="other" if line.kind == LineKind.OTHER else "garment",
                       description_en=line.description_en, description_bn=line.description_bn,
                       quantity=line.quantity, unit_price_paisa=line.unit_price_paisa,
                       amount_paisa=line.amount_paisa, sort_order=line.sort_order)
        for line in quote.lines.all() if line.kind != LineKind.DELIVERY])


def order_from_quote(*, request: WorkRequest, quote, customer, details: DeliveryDetails,
                     http_request=None) -> FerryOrder:
    """The customer accepted a custom quote: create the order and its invoice. Caller holds
    the request lock and has already recorded the acceptance (request is ACCEPTED)."""
    from apps.billing.invoices import issue_for_order

    detail = request.ferryrequest
    plan = quote_plan(quote)
    order = FerryOrder.objects.create(
        request=request, quote=quote,
        **_order_fields(details, plan, detail.delivery_zone, detail.delivery_area_en,
                        detail.delivery_area_bn, quote.lead_time))
    _order_lines_from_quote(order, quote)
    build_obligations(order)
    invoice = issue_for_order(order)
    transition(request, S.CONFIRMED, actor=customer, note=f"order placed from quote "
               f"v{quote.revision}", system_message=_placed_message(request, order, invoice))
    _notify_placed(request, order, invoice)
    AuditEvent.record(http_request, "order.placed", order, before={}, after={
        "reference": request.reference, "quote": quote.revision,
        "total_paisa": order.total_paisa, "payment_method": order.payment_method,
        "advance_percent": order.advance_percent, "upfront_paisa": order.upfront_paisa})
    return order


def amend_order(*, request: WorkRequest, quote, customer, http_request=None) -> FerryOrder:
    """The customer accepted a revised agreement for a placed order. The order takes the new
    terms; the old invoice is cancelled and an amended invoice replaces it. Caller holds the
    request lock and has marked the revision accepted."""
    from apps.billing.invoices import issue_for_order, void_invoice

    order = FerryOrder.objects.select_for_update().get(pk=request.pk)
    before = {"quote": order.quote.revision if order.quote else None,
              "total_paisa": order.total_paisa, "upfront_paisa": order.upfront_paisa,
              "payment_method": order.payment_method}
    plan = quote_plan(quote)
    for name, value in {
        "quote": quote, "payment_method": plan.method, "advance_percent": plan.advance_percent,
        "items_paisa": plan.items_paisa, "discount_paisa": plan.discount_paisa,
        "delivery_fee_paisa": plan.delivery_fee_paisa, "total_paisa": plan.total_paisa,
        "upfront_paisa": plan.upfront_paisa, "balance_paisa": plan.balance_paisa,
        "balance_due": plan.balance_due, "lead_time": quote.lead_time,
    }.items():
        setattr(order, name, value)
    order.save()
    order.lines.all().delete()
    _order_lines_from_quote(order, quote)
    build_obligations(order)
    previous = order.current_invoice
    if previous:
        void_invoice(previous, "replaced by an amended invoice")
    invoice = issue_for_order(order, amends=previous)
    with override(request.language):
        message = _("You accepted the change (version %(revision)s). Your order now follows "
                    "the new terms and invoice %(invoice)s replaces the earlier one. "
                    "Payment: %(terms)s.") % {
            "revision": quote.revision, "invoice": invoice.reference,
            "terms": payment_terms(order, request.language)}
    add_system_message(request.thread, message)
    request.events.create(actor=customer, from_status=request.status, to_status=request.status,
                          note=f"order amended by quote v{quote.revision}")
    _notify_placed(request, order, invoice, amended=True)
    AuditEvent.record(http_request, "order.amended", order, before=before, after={
        "quote": quote.revision, "total_paisa": order.total_paisa,
        "upfront_paisa": order.upfront_paisa, "payment_method": order.payment_method})
    return order


# --- cancellation ------------------------------------------------------------------------------

def cancel_order(*, reference: str, staff, reason: str = "", http_request=None) -> bool:
    """Staff cancel a placed order before it is dispatched. Voids the invoice, withdraws any
    proposed change and emails the customer once. Returns False if no longer possible."""
    from apps.billing.invoices import void_invoice
    from apps.billing.quotes import withdraw_live_quotes
    from apps.promotions.services import release_for_order

    reason = reason.strip()[:500]
    with transaction.atomic():
        request = lock_request(reference=reference, kind=RequestKind.FERRY)
        order = FerryOrder.objects.select_for_update().filter(pk=request.pk).first()
        if order is None or not order.can_amend or request.status != S.CONFIRMED:
            return False
        order.status = FerryOrder.Status.CANCELLED
        order.cancelled_at = timezone.now()
        order.cancelled_by = staff
        order.cancel_reason = reason
        order.save(update_fields=["status", "cancelled_at", "cancelled_by", "cancel_reason",
                                  "updated_at"])
        for invoice in order.invoices.filter(status="issued"):
            void_invoice(invoice, "order cancelled")
        close_obligations(order)
        release_for_order(order)
        refund_due = received_paisa(order)
        withdraw_live_quotes(request)
        with override(request.language):
            message = _("Ferry has cancelled order %(ref)s. Its invoice is cancelled too.") % {
                "ref": request.reference}
            if refund_due:
                message += " " + _("The %(amount)s you paid will be refunded.") % {
                    "amount": format_bdt(refund_due, request.language)}
        transition(request, S.CANCELLED, actor=staff, note="order cancelled",
                   system_message=message + (f"\n\n{reason}" if reason else ""))
        queue_email(f"request-status:{request.pk}:cancelled", request.customer,
                    "request_status", {
                        "brand": "ferry", "reference": request.reference, "status": "cancelled",
                        "order": True, "reason": reason,
                        "action_url": customer_link(request.customer, request)})
        AuditEvent.record(http_request, "order.cancelled", order, before={
            "status": FerryOrder.Status.PLACED}, after={"status": order.status,
                                                        "reason": reason})
    return True
