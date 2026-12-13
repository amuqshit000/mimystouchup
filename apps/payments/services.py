"""Payment and fulfilment commands for Ferry orders.

Every command locks the order's request row first (the same lock the order and quote commands
take), so verification, amendments, cancellation and fulfilment can't interleave. Verifying the
same payment twice is a no-op, and a bKash transaction ID can be verified only once (also
enforced by the database). Production, packing and dispatch are released only once the required
payment is verified.
"""

import enum
import re

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, override

from apps.audit.models import AuditEvent
from apps.core.money import format_bdt
from apps.ferry.models import FerryOrder
from apps.notifications.outbox import customer_link, queue_email, staff_recipients
from apps.workflow.models import RequestKind, RequestStatus
from apps.workflow.services import add_system_message, can_transition, lock_request, transition

from .models import Allocation, Obligation, Payment, Refund

TRX_ID = re.compile(r"^[A-Z0-9]{8,12}$")
MAX_PENDING_PER_ORDER = 3

F = FerryOrder.Fulfilment
P = FerryOrder.PaymentStatus


class PaymentError(Exception):
    pass


def _lock(order_or_ref) -> tuple:
    """Lock the request and order rows. Returns (request, order)."""
    reference = order_or_ref if isinstance(order_or_ref, str) else order_or_ref.request.reference
    request = lock_request(reference=reference, kind=RequestKind.FERRY)
    order = FerryOrder.objects.select_for_update().get(pk=request.pk)
    return request, order


# --- obligations --------------------------------------------------------------------------------

def build_obligations(order: FerryOrder) -> None:
    """What the customer owes for the order's current terms, after any verified payments.
    Called when an order is placed and after an agreed change (caller holds the lock)."""
    paid_by_kind = {}
    for obligation in order.obligations.filter(status=Obligation.Status.OPEN):
        paid = obligation.paid_paisa
        paid_by_kind[obligation.kind] = paid
        if paid:
            # Keep what was paid on record, then close it; the new obligation covers the rest.
            obligation.amount_paisa = paid
            obligation.status = Obligation.Status.PAID
            obligation.save(update_fields=["amount_paisa", "status"])
        else:
            obligation.status = Obligation.Status.CANCELLED
            obligation.save(update_fields=["status"])
    verified = order.verified_paisa
    upfront_left = max(order.upfront_paisa - verified, 0)
    balance_left = order.total_paisa - max(order.upfront_paisa, verified)
    if upfront_left:
        Obligation.objects.create(order=order, kind=Obligation.Kind.UPFRONT, method="bkash",
                                  amount_paisa=upfront_left)
    if balance_left > 0:
        cod = order.payment_method == "cod"
        Obligation.objects.create(
            order=order, kind=Obligation.Kind.COD if cod else Obligation.Kind.BALANCE,
            method="cash" if cod else "bkash", amount_paisa=balance_left)
    _refresh_payment_status(order)


def _refresh_payment_status(order: FerryOrder) -> None:
    verified = order.verified_paisa
    if verified >= order.total_paisa:
        status = P.PAID
    elif verified >= order.upfront_paisa and verified > 0:
        status = P.ADVANCE_PAID
    else:
        status = P.AWAITING
    if order.payment_status != status:
        order.payment_status = status
        order.save(update_fields=["payment_status", "updated_at"])


def _unallocated_paisa(order: FerryOrder) -> int:
    """Verified money that didn't fit any obligation (an over-payment)."""
    return sum(p.amount_paisa - p.allocated_paisa
               for p in order.payments.filter(status=Payment.Status.VERIFIED))


def received_paisa(order: FerryOrder) -> int:
    """All verified money for the order, including any over-payment, less refunds."""
    return order.verified_paisa + _unallocated_paisa(order) - order.refunded_paisa


def close_obligations(order: FerryOrder) -> None:
    """The order was cancelled: nothing more is due."""
    order.obligations.filter(status=Obligation.Status.OPEN).update(
        status=Obligation.Status.CANCELLED)


def payable_obligations(order: FerryOrder):
    """Open bKash obligations the customer can pay now."""
    return order.obligations.filter(status=Obligation.Status.OPEN, method="bkash")


# --- customer submits a bKash transaction ID ----------------------------------------------------

def normalise_reference(value: str) -> str:
    return re.sub(r"[\s-]", "", value or "").upper()


def submit_bkash(*, reference: str, customer, obligation_id: int, trx_id: str,
                 amount_paisa: int, sender_number: str = "", replaces: Payment | None = None
                 ) -> Payment:
    """Record a transaction ID the customer says they sent. Unverified until staff check it."""
    trx_id = normalise_reference(trx_id)
    if not TRX_ID.match(trx_id):
        raise PaymentError(_("A bKash transaction ID has 8 to 12 letters and numbers, "
                             "e.g. 9BC4D7EF2A."))
    if amount_paisa <= 0:
        raise PaymentError(_("Enter the amount you sent."))
    with transaction.atomic():
        request = lock_request(reference=reference, customer=customer, kind=RequestKind.FERRY)
        order = FerryOrder.objects.select_for_update().get(pk=request.pk)
        if order.status != FerryOrder.Status.PLACED:
            raise PaymentError(_("This order isn't waiting for a payment."))
        obligation = payable_obligations(order).filter(pk=obligation_id).first()
        if obligation is None:
            raise PaymentError(_("This payment is no longer due. Please refresh the page."))
        same = order.payments.filter(method=Payment.Method.BKASH, reference=trx_id).first()
        if same and same.status == Payment.Status.PENDING:
            return same  # double click or resubmission of the same ID
        if Payment.objects.filter(method=Payment.Method.BKASH, reference=trx_id,
                                  status__in=[Payment.Status.PENDING,
                                              Payment.Status.VERIFIED]).exists():
            raise PaymentError(_("This transaction ID has already been used. Please check it "
                                 "and try again, or message Ferry."))
        pending = order.payments.filter(status=Payment.Status.PENDING).count()
        if pending >= MAX_PENDING_PER_ORDER:
            raise PaymentError(_("Ferry is still checking your earlier payments. Please wait "
                                 "for them, or message Ferry in the chat."))
        if replaces is not None and (replaces.order_id != order.pk
                                     or replaces.status != Payment.Status.REJECTED):
            replaces = None
        if replaces is None:  # a new ID after a rejected one is its correction
            replaces = (order.payments.filter(status=Payment.Status.REJECTED,
                                              obligation=obligation, correction__isnull=True)
                        .order_by("-submitted_at").first())
        try:
            with transaction.atomic():
                payment = Payment.objects.create(
                    order=order, obligation=obligation, method=Payment.Method.BKASH,
                    reference=trx_id, sender_number=re.sub(r"[^\d+]", "", sender_number)[:20],
                    amount_paisa=amount_paisa, submitted_by=customer, replaces=replaces)
        except IntegrityError:
            raise PaymentError(_("This transaction ID has already been used. Please check it "
                                 "and try again, or message Ferry.")) from None
        with override(request.language):
            add_system_message(request.thread, _(
                "You sent bKash transaction ID %(trx)s for %(amount)s. Ferry will check it and "
                "confirm here.") % {"trx": trx_id,
                                    "amount": format_bdt(amount_paisa, request.language)})
        for staff in staff_recipients():
            queue_email(f"staff-payment:{payment.pk}", staff, "staff_request_update", {
                "reference": request.reference, "event": "payment",
                "customer_name": customer.get_full_name(), "total_paisa": amount_paisa,
                "trx": trx_id, "action_url": request.get_staff_url() + "#payments"})
    return payment


# --- staff verify or reject -----------------------------------------------------------------

class VerifyResult(enum.Enum):
    VERIFIED = "verified"
    ALREADY_VERIFIED = "already"
    REJECTED_BEFORE = "rejected"
    DUPLICATE = "duplicate"


def _allocate(order: FerryOrder, payment: Payment) -> int:
    """Count a verified payment towards its obligation, then any other open ones of the same
    method. Returns the unallocated (over-paid) amount."""
    left = payment.amount_paisa
    candidates = list(order.obligations.filter(status=Obligation.Status.OPEN)
                      .order_by("created_at", "pk"))
    if payment.obligation_id:
        candidates.sort(key=lambda o: o.pk != payment.obligation_id)
    for obligation in candidates:
        if left <= 0:
            break
        need = obligation.remaining_paisa
        if need <= 0:
            continue
        amount = min(need, left)
        Allocation.objects.create(payment=payment, obligation=obligation, amount_paisa=amount)
        left -= amount
        if amount >= need:
            obligation.status = Obligation.Status.PAID
            obligation.save(update_fields=["status"])
    return left


def verify_payment(*, payment_id: int, staff, http_request=None) -> VerifyResult:
    with transaction.atomic():
        order_ref = (Payment.objects.filter(pk=payment_id)
                     .values_list("order__request__reference", flat=True).first())
        if order_ref is None:
            raise Payment.DoesNotExist
        request, order = _lock(order_ref)
        payment = Payment.objects.select_for_update().get(pk=payment_id)
        if payment.status == Payment.Status.VERIFIED:
            return VerifyResult.ALREADY_VERIFIED
        if payment.status == Payment.Status.REJECTED:
            return VerifyResult.REJECTED_BEFORE
        if payment.reference and Payment.objects.filter(
                method=payment.method, reference=payment.reference,
                status=Payment.Status.VERIFIED).exclude(pk=payment.pk).exists():
            return VerifyResult.DUPLICATE
        before = {"payment_status": order.payment_status, "verified_paisa": order.verified_paisa}
        payment.status = Payment.Status.VERIFIED
        payment.reviewed_by, payment.reviewed_at = staff, timezone.now()
        payment.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        extra = _allocate(order, payment)
        _refresh_payment_status(order)
        order.refresh_from_db()
        language = request.language
        with override(language):
            if payment.method == Payment.Method.CASH:
                message = _("The cash payment of %(amount)s collected on delivery has been "
                            "received. Thank you!")
            else:
                message = _("Your bKash payment %(trx)s of %(amount)s has been verified. "
                            "Thank you!")
            message = message % {"trx": payment.reference,
                                 "amount": format_bdt(payment.amount_paisa, language)}
            if extra:
                message += " " + _("You paid %(extra)s more than was due; Ferry will contact "
                                   "you about it.") % {"extra": format_bdt(extra, language)}
        add_system_message(request.thread, message)
        queue_email(f"payment-verified:{payment.pk}", request.customer, "payment_update", {
            "brand": "ferry", "reference": request.reference, "verified": True,
            "method": payment.method, "trx": payment.reference,
            "amount_paisa": payment.amount_paisa, "outstanding_paisa": order.outstanding_paisa,
            "action_url": customer_link(request.customer, request, "#order")})
        AuditEvent.record(http_request, "payment.verified", payment, before=before, after={
            "payment_status": order.payment_status, "verified_paisa": order.verified_paisa,
            "reference": payment.reference, "amount_paisa": payment.amount_paisa,
            "unallocated_paisa": extra})
        _maybe_complete(request, order, staff)
    return VerifyResult.VERIFIED


def reject_payment(*, payment_id: int, staff, reason: str, http_request=None) -> bool:
    reason = (reason or "").strip()[:300]
    with transaction.atomic():
        order_ref = (Payment.objects.filter(pk=payment_id)
                     .values_list("order__request__reference", flat=True).first())
        if order_ref is None:
            return False
        request, _order = _lock(order_ref)
        payment = Payment.objects.select_for_update().get(pk=payment_id)
        if payment.status != Payment.Status.PENDING:
            return False
        payment.status = Payment.Status.REJECTED
        payment.reviewed_by, payment.reviewed_at = staff, timezone.now()
        payment.rejection_reason = reason
        payment.save(update_fields=["status", "reviewed_by", "reviewed_at", "rejection_reason"])
        if payment.method == Payment.Method.BKASH:
            with override(request.language):
                message = _("Ferry couldn't match bKash transaction ID %(trx)s to a payment. "
                            "Please check it and send the correct one from your order page.") % {
                    "trx": payment.reference}
            add_system_message(request.thread, message + (f"\n\n{reason}" if reason else ""))
            queue_email(f"payment-rejected:{payment.pk}", request.customer, "payment_update", {
                "brand": "ferry", "reference": request.reference, "verified": False,
                "trx": payment.reference, "amount_paisa": payment.amount_paisa,
                "reason": reason,
                "action_url": customer_link(request.customer, request, "#order")})
        AuditEvent.record(http_request, "payment.rejected", payment,
                          before={"status": "pending"}, after={"status": "rejected",
                                                               "reason": reason})
    return True


# --- cash on delivery ---------------------------------------------------------------------------

def record_cash(*, reference: str, staff, amount_paisa: int, courier: str = "", note: str = "",
                http_request=None) -> Payment:
    """The courier collected cash. It counts once reconciled (the money actually arrived)."""
    if amount_paisa <= 0:
        raise PaymentError(_("Enter the amount collected."))
    with transaction.atomic():
        request, order = _lock(reference)
        obligation = order.obligations.filter(status=Obligation.Status.OPEN,
                                              kind=Obligation.Kind.COD).first()
        if obligation is None or order.fulfilment_status not in (F.DISPATCHED, F.DELIVERED):
            raise PaymentError(_("Cash can be recorded once a cash-on-delivery order is on its "
                                 "way."))
        if order.payments.filter(method=Payment.Method.CASH,
                                 status=Payment.Status.PENDING).exists():
            raise PaymentError(_("Cash for this order is already waiting to be reconciled."))
        payment = Payment.objects.create(
            order=order, obligation=obligation, method=Payment.Method.CASH,
            amount_paisa=amount_paisa, courier=courier.strip()[:80], note=note.strip()[:300],
            submitted_by=staff)
        AuditEvent.record(http_request, "payment.cash_recorded", payment, before={}, after={
            "amount_paisa": amount_paisa, "courier": payment.courier})
    return payment


# --- refunds -------------------------------------------------------------------------------------

def record_refund(*, reference: str, staff, amount_paisa: int, method: str, refund_ref: str = "",
                  note: str = "", http_request=None) -> Refund:
    with transaction.atomic():
        request, order = _lock(reference)
        # A cancelled order can be refunded in full; otherwise only an over-payment.
        received = order.verified_paisa + _unallocated_paisa(order)
        keep = 0 if order.is_cancelled else order.total_paisa
        refundable = max(received - keep, 0) - order.refunded_paisa
        if amount_paisa <= 0 or amount_paisa > refundable:
            raise PaymentError(_("The refund can be at most %(max)s.") % {
                "max": format_bdt(max(refundable, 0))})
        if method not in Payment.Method.values:
            raise PaymentError(_("Choose how the money was returned."))
        refund = Refund.objects.create(order=order, amount_paisa=amount_paisa, method=method,
                                       reference=refund_ref.strip()[:40],
                                       note=note.strip()[:300], recorded_by=staff)
        with override(request.language):
            add_system_message(request.thread, _("Ferry has refunded %(amount)s to you.") % {
                "amount": format_bdt(amount_paisa, request.language)})
        AuditEvent.record(http_request, "payment.refunded", refund, before={
            "refunded_paisa": order.refunded_paisa - amount_paisa}, after={
            "refunded_paisa": order.refunded_paisa, "method": method})
    return refund


# --- fulfilment -----------------------------------------------------------------------------------

NEXT_STEPS = {
    F.WAITING: (F.IN_PRODUCTION, F.PACKED),
    F.IN_PRODUCTION: (F.PACKED,),
    F.PACKED: (F.DISPATCHED,),
    F.DISPATCHED: (F.DELIVERED,),
    F.DELIVERED: (),
}

STEP_MESSAGES = {
    F.IN_PRODUCTION: gettext_lazy("Good news: Ferry has started making your order."),
    F.PACKED: gettext_lazy("Your order is packed and will be handed to the courier soon."),
    F.DISPATCHED: gettext_lazy("Your order is on its way with %(carrier)s."),
    F.DELIVERED: gettext_lazy("Your order has been delivered. We hope you love it!"),
}


def blocked_reason(order: FerryOrder, step: str) -> str:
    """Why staff can't move the order to this step yet ('' if they can)."""
    if order.status != FerryOrder.Status.PLACED:
        return str(gettext_lazy("This order is closed."))
    if step not in NEXT_STEPS.get(order.fulfilment_status, ()):
        return str(gettext_lazy("That step isn't next for this order."))
    if step in (F.IN_PRODUCTION, F.PACKED) and not order.advance_covered:
        return str(gettext_lazy("Verify the advance payment first."))
    if step == F.DISPATCHED and not order.can_dispatch_payment:
        return str(gettext_lazy("Verify the payment due before dispatch first."))
    return ""


def advance_fulfilment(*, reference: str, staff, step: str, carrier: str = "",
                       tracking_number: str = "", tracking_url: str = "",
                       http_request=None) -> FerryOrder:
    with transaction.atomic():
        request, order = _lock(reference)
        reason = blocked_reason(order, step)
        if reason:
            raise PaymentError(reason)
        if step == F.DISPATCHED and not carrier.strip():
            raise PaymentError(_("Enter the courier."))
        before = order.fulfilment_status
        order.fulfilment_status = step
        fields = ["fulfilment_status", "updated_at"]
        now = timezone.now()
        if step == F.DISPATCHED:
            order.carrier = carrier.strip()[:80]
            order.tracking_number = tracking_number.strip()[:80]
            order.tracking_url, order.dispatched_at = tracking_url.strip(), now
            fields += ["carrier", "tracking_number", "tracking_url", "dispatched_at"]
        if step == F.DELIVERED:
            order.delivered_at = now
            fields.append("delivered_at")
        order.save(update_fields=fields)
        with override(request.language):
            message = str(STEP_MESSAGES[step]) % {"carrier": order.carrier}
            if step == F.DISPATCHED and order.tracking_number:
                message += " " + _("Tracking number: %(number)s.") % {
                    "number": order.tracking_number}
            if step == F.DISPATCHED and order.payment_method == "cod" and order.outstanding_paisa:
                message += " " + _("Please keep %(amount)s ready for the courier.") % {
                    "amount": format_bdt(order.outstanding_paisa, request.language)}
        add_system_message(request.thread, message)
        request.events.create(actor=staff, from_status=request.status, to_status=request.status,
                              note=f"fulfilment: {step}")
        if step == F.DISPATCHED:
            queue_email(f"order-dispatched:{request.pk}", request.customer, "order_dispatched", {
                "brand": "ferry", "reference": request.reference, "carrier": order.carrier,
                "tracking_number": order.tracking_number, "tracking_url": order.tracking_url,
                "cod_due_paisa": order.outstanding_paisa if order.payment_method == "cod" else 0,
                "action_url": customer_link(request.customer, request, "#order")})
        AuditEvent.record(http_request, "order.fulfilment", order, before={"fulfilment": before},
                          after={"fulfilment": step, "carrier": order.carrier,
                                 "tracking_number": order.tracking_number})
        _maybe_complete(request, order, staff)
    return order


def _maybe_complete(request, order: FerryOrder, staff) -> None:
    """Delivered and paid in full (cash reconciled): the order is completed."""
    order.refresh_from_db()
    if (order.status == FerryOrder.Status.PLACED and order.fulfilment_status == F.DELIVERED
            and order.payment_status == P.PAID):
        order.status = FerryOrder.Status.COMPLETED
        order.save(update_fields=["status", "updated_at"])
        if can_transition(request, RequestStatus.COMPLETED):
            transition(request, RequestStatus.COMPLETED, actor=staff, note="delivered and paid")


# --- page context ---------------------------------------------------------------------------

def customer_context(order: FerryOrder, *, form=None) -> dict:
    """Payment panel data for the customer's order page."""
    from apps.integrations import payment_adapter

    from .forms import BkashSubmissionForm

    adapter = payment_adapter()
    due = []
    if order.status == FerryOrder.Status.PLACED:
        for obligation in payable_obligations(order):
            remaining = obligation.remaining_paisa
            checking = sum(p.amount_paisa for p in obligation.payments.filter(
                status=Payment.Status.PENDING))
            bound = form is not None and form.data.get("obligation") == str(obligation.pk)
            due.append({
                "obligation": obligation, "remaining_paisa": remaining,
                # Already sent enough: show "being checked" instead of asking again.
                "being_checked": checking >= remaining and not bound,
                "instructions": adapter.instructions(remaining, order.request.reference),
                "form": form if bound else BkashSubmissionForm(initial={
                    "obligation": obligation.pk, "amount": remaining // 100}),
            })
    payments = list(order.payments.select_related("correction"))
    return {"payments_due": due, "payment_history": payments,
            "can_correct": [p for p in payments if p.status == Payment.Status.REJECTED
                            and not hasattr(p, "correction")]}


def staff_context(order: FerryOrder) -> dict:
    from .forms import CashForm, FulfilmentForm, RefundForm, VerifyForm

    steps = []
    for step in NEXT_STEPS.get(order.fulfilment_status, ()):
        steps.append({"step": step, "label": F(step).label,
                      "blocked": blocked_reason(order, step)})
    cod_open = order.obligations.filter(status=Obligation.Status.OPEN,
                                        kind=Obligation.Kind.COD).first()
    received = received_paisa(order)
    refundable = received if order.is_cancelled else max(received - order.total_paisa, 0)
    return {
        "obligations": list(order.obligations.exclude(status=Obligation.Status.CANCELLED)),
        "payments": list(order.payments.select_related("submitted_by", "reviewed_by")),
        "refunds": list(order.refunds.all()),
        "verify_form": VerifyForm(),
        "next_steps": steps,
        "fulfilment_form": FulfilmentForm(initial={"carrier": order.carrier}),
        "cash_form": CashForm(initial={"amount": cod_open.remaining_paisa // 100,
                                       "courier": order.carrier}) if cod_open else None,
        "can_record_cash": bool(cod_open and order.fulfilment_status in (F.DISPATCHED,
                                                                         F.DELIVERED)
                                and not order.payments.filter(
                                    method="cash", status="pending").exists()),
        "refundable_paisa": refundable,
        "refund_form": RefundForm(initial={"amount": refundable // 100, "method": "bkash"})
        if refundable > 0 else None,
    }
