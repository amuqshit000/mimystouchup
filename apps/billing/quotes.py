"""Quote commands. Each locks the request row, checks the state machine, and records history,
chat updates, emails and audit entries in the same transaction.

Only the current revision can be accepted: an older, expired, withdrawn or superseded revision
fails, and accepting the same revision twice is a harmless no-op.
"""

import enum
from dataclasses import dataclass, field
from datetime import datetime

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.audit.models import AuditEvent
from apps.core.money import format_bdt
from apps.notifications.outbox import (
    customer_link,
    queue_email,
    staff_recipients,
    supersede_pending,
)
from apps.workflow.models import RequestKind, RequestStatus, WorkRequest
from apps.workflow.services import add_system_message, can_transition, lock_request, transition

from .models import LineKind, Quote, QuoteAcceptance, QuoteLine

S = RequestStatus

QUOTABLE = {S.RECEIVED, S.DISCUSSING, S.QUOTED, S.ACCEPTED, S.EXPIRED}


class QuoteError(Exception):
    pass


@dataclass
class LineInput:
    kind: str
    description_en: str
    quantity: int
    unit_price_paisa: int
    description_bn: str = ""
    service: object = None

    @property
    def amount_paisa(self) -> int:
        return self.quantity * self.unit_price_paisa


@dataclass
class QuoteInput:
    lines: list[LineInput]
    valid_until: datetime
    submission_key: object
    discount_paisa: int = 0
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    travel_before_minutes: int = 0
    travel_after_minutes: int = 0
    note: str = ""
    # Ferry terms
    payment_method: str = ""
    advance_percent: int | None = None
    lead_time: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def subtotal_paisa(self) -> int:
        return sum(line.amount_paisa for line in self.lines)

    @property
    def total_paisa(self) -> int:
        return self.subtotal_paisa - self.discount_paisa


def current_quote(request: WorkRequest) -> Quote | None:
    """The newest live revision (sent or accepted), if any."""
    return request.quotes.filter(status__in=Quote.LIVE).first()


def _order(request: WorkRequest):
    return getattr(request, "ferryorder", None) if request.kind == RequestKind.FERRY else None


def is_amendment(request: WorkRequest) -> bool:
    """A quote on a placed Ferry order proposes a change to the agreement in force."""
    return request.kind == RequestKind.FERRY and request.status == S.CONFIRMED


def can_quote(request: WorkRequest) -> bool:
    if is_amendment(request):
        order = _order(request)
        return order is not None and order.can_amend
    return request.status in QUOTABLE and can_transition(request, S.QUOTED)


def latest_quote(request: WorkRequest) -> Quote | None:
    return request.quotes.order_by("-revision").first()


def _set_status(quote: Quote, status: str) -> None:
    quote.status = status
    quote.status_changed_at = timezone.now()
    quote.save(update_fields=["status", "status_changed_at"])


def _email_context(request, quote, amendment=False) -> dict:
    return {
        "brand": "ferry" if request.kind == RequestKind.FERRY else "touchup",
        "amendment": amendment, "reference": request.reference, "revision": quote.revision,
        "total_paisa": quote.total_paisa, "valid_until": quote.valid_until.isoformat(),
        "starts_at": quote.starts_at.isoformat() if quote.starts_at else "",
        "action_url": customer_link(request.customer, request, "#quote"),
    }


def issue_quote(*, reference: str, staff, data: QuoteInput, http_request=None) -> Quote:
    """Send a new revision. Supersedes the live one and replaces any queued older notice."""
    if not data.lines:
        raise QuoteError("A quote needs at least one line.")
    if data.discount_paisa > data.subtotal_paisa:
        raise QuoteError("The discount is larger than the subtotal.")
    with transaction.atomic():
        request = lock_request(reference=reference)
        existing = request.quotes.filter(submission_key=data.submission_key).first()
        if existing:
            return existing  # double click or retry of the same form
        if not can_quote(request):
            raise QuoteError(f"{reference} can't be quoted in status {request.status}")
        ferry = request.kind == RequestKind.FERRY
        if ferry:
            _check_ferry_terms(data)
        amendment = is_amendment(request)
        previous = latest_quote(request)
        # A proposed change replaces an earlier unanswered proposal, but the accepted
        # agreement of a placed order stays in force until the customer accepts the change.
        replaced = Quote.Status.SENT if amendment else Quote.LIVE
        for live in request.quotes.filter(status__in=[replaced] if amendment else replaced):
            _set_status(live, Quote.Status.SUPERSEDED)
        quote = Quote.objects.create(
            request=request, revision=(previous.revision if previous else 0) + 1,
            submission_key=data.submission_key, starts_at=data.starts_at, ends_at=data.ends_at,
            travel_before_minutes=data.travel_before_minutes,
            travel_after_minutes=data.travel_after_minutes,
            subtotal_paisa=data.subtotal_paisa, discount_paisa=data.discount_paisa,
            total_paisa=data.total_paisa, valid_until=data.valid_until, note=data.note.strip(),
            payment_method=data.payment_method if ferry else "",
            advance_percent=data.advance_percent if ferry else None,
            lead_time=data.lead_time.strip()[:120] if ferry else "", created_by=staff,
        )
        QuoteLine.objects.bulk_create([
            QuoteLine(quote=quote, kind=line.kind, service=line.service,
                      description_en=line.description_en[:200],
                      description_bn=line.description_bn[:200], quantity=line.quantity,
                      unit_price_paisa=line.unit_price_paisa, amount_paisa=line.amount_paisa,
                      sort_order=index)
            for index, line in enumerate(data.lines)
        ])
        with override(request.language):
            if amendment:
                message = _("Ferry has proposed a change to your order (version %(revision)s): "
                            "%(total)s. Your order stays as agreed unless you accept it.")
            elif ferry and quote.revision == 1:
                message = _("Ferry has sent you a quote: %(total)s. Please review it on your "
                            "order page and accept it or ask for changes.")
            elif ferry:
                message = _("Ferry has sent a revised quote (version %(revision)s): %(total)s. "
                            "It replaces the earlier version.")
            elif quote.revision == 1:
                message = _("Mimy has sent you a quote: %(total)s. Please review it on your "
                            "request page and accept it or ask for changes.")
            else:
                message = _("Mimy has sent a revised quote (version %(revision)s): %(total)s. "
                            "It replaces the earlier version.")
            message = message % {"total": format_bdt(quote.total_paisa, request.language),
                                 "revision": quote.revision}
        if amendment:
            add_system_message(request.thread, message)
            request.events.create(actor=staff, from_status=request.status,
                                  to_status=request.status,
                                  note=f"change proposed: quote v{quote.revision}")
        else:
            transition(request, S.QUOTED, actor=staff, note=f"quote v{quote.revision}",
                       system_message=message)
        # Send the latest quote promptly; an older notice still waiting in the queue is dropped.
        supersede_pending(f"quote:{request.pk}:", request.customer.email)
        queue_email(f"quote:{request.pk}:{quote.revision}", request.customer, "quote_sent",
                    _email_context(request, quote, amendment))
        AuditEvent.record(http_request, "quote.issued", quote, before={
            "revision": previous.revision if previous else None,
            "total_paisa": previous.total_paisa if previous else None,
        }, after={"revision": quote.revision, "total_paisa": quote.total_paisa,
                  "discount_paisa": quote.discount_paisa,
                  "starts_at": quote.starts_at.isoformat() if quote.starts_at else None})
    return quote


def _check_ferry_terms(data: QuoteInput) -> None:
    from apps.ferry.orders import OrderError, payment_plan

    if not any(line.kind in (LineKind.GARMENT, LineKind.OTHER) for line in data.lines):
        raise QuoteError("A Ferry quote needs at least one item.")
    items = sum(line.amount_paisa for line in data.lines if line.kind != LineKind.DELIVERY)
    delivery = sum(line.amount_paisa for line in data.lines if line.kind == LineKind.DELIVERY)
    try:
        payment_plan(items_paisa=items, discount_paisa=data.discount_paisa,
                     delivery_fee_paisa=delivery, method=data.payment_method,
                     advance_percent=data.advance_percent)
    except OrderError as exc:
        raise QuoteError(str(exc)) from exc


class AcceptResult(enum.Enum):
    ACCEPTED = "accepted"
    ALREADY_ACCEPTED = "already"
    NOT_CURRENT = "not_current"  # superseded, withdrawn or changes requested
    EXPIRED = "expired"
    NOT_FOUND = "not_found"


def _expire(request: WorkRequest, quote: Quote) -> None:
    """Mark a sent quote expired (caller holds the request lock)."""
    _set_status(quote, Quote.Status.EXPIRED)
    if is_amendment(request):
        with override(request.language):
            add_system_message(request.thread, _(
                "The proposed change (version %(revision)s) has expired. Your order stays as "
                "agreed.") % {"revision": quote.revision})
    elif request.status == S.QUOTED:
        with override(request.language):
            if request.kind == RequestKind.FERRY:
                message = _("This quote has expired. Message Ferry if you'd still like to "
                            "order and we can send a new one.")
            else:
                message = _("This quote has expired. Message Mimy if you'd still like to book "
                            "and she can send a new one.")
        transition(request, S.EXPIRED, note=f"quote v{quote.revision} expired",
                   system_message=message)
        queue_email(f"request-status:{request.pk}:expired:{quote.revision}", request.customer,
                    "request_status", {"reference": request.reference, "status": "expired",
                                       "action_url": customer_link(request.customer, request)})


def accept_quote(*, reference: str, customer, revision: int, ip_address=None,
                 details=None, http_request=None) -> AcceptResult:
    """Accept one exact revision. For a Ferry request this places the order (details: the
    delivery address, required) or, for a placed order, applies the agreed change."""
    with transaction.atomic():
        try:
            request = lock_request(reference=reference, customer=customer)
        except WorkRequest.DoesNotExist:
            return AcceptResult.NOT_FOUND
        quote = request.quotes.filter(revision=revision).first()
        if quote is None:
            return AcceptResult.NOT_FOUND
        if quote.status == Quote.Status.ACCEPTED:
            return AcceptResult.ALREADY_ACCEPTED
        if quote.status == Quote.Status.EXPIRED:
            return AcceptResult.EXPIRED
        amendment = is_amendment(request)
        if quote.status != Quote.Status.SENT:
            return AcceptResult.NOT_CURRENT
        if amendment:
            order = _order(request)
            if order is None or not order.can_amend:
                return AcceptResult.NOT_CURRENT
        elif request.status != S.QUOTED:
            return AcceptResult.NOT_CURRENT
        now = timezone.now()
        if quote.valid_until <= now or (quote.starts_at and quote.starts_at <= now):
            _expire(request, quote)
            return AcceptResult.EXPIRED
        ferry = request.kind == RequestKind.FERRY
        if ferry and not amendment and details is None:
            raise ValueError("A Ferry order needs the delivery details")
        QuoteAcceptance.objects.create(quote=quote, accepted_by=customer, ip_address=ip_address)
        if amendment:
            for agreed in request.quotes.filter(status=Quote.Status.ACCEPTED):
                _set_status(agreed, Quote.Status.SUPERSEDED)
        _set_status(quote, Quote.Status.ACCEPTED)
        if ferry:
            from apps.ferry.orders import amend_order, order_from_quote

            if amendment:
                amend_order(request=request, quote=quote, customer=customer,
                            http_request=http_request)
            else:
                transition(request, S.ACCEPTED, actor=customer,
                           note=f"accepted quote v{revision}")
                order_from_quote(request=request, quote=quote, customer=customer,
                                 details=details, http_request=http_request)
            return AcceptResult.ACCEPTED
        with override(request.language):
            message = _("You accepted quote version %(revision)s. Mimy will now check her "
                        "calendar and confirm your booking.") % {"revision": quote.revision}
        transition(request, S.ACCEPTED, actor=customer, note=f"accepted quote v{revision}",
                   system_message=message)
        for staff in staff_recipients():
            queue_email(f"staff-quote-accepted:{quote.pk}", staff, "staff_request_update", {
                "reference": request.reference, "event": "accepted", "revision": quote.revision,
                "customer_name": customer.get_full_name(),
                "action_url": request.get_staff_url()})
    return AcceptResult.ACCEPTED


def request_changes(*, reference: str, customer, revision: int, message: str = "") -> bool:
    """Customer asks for changes to the current revision. It can no longer be accepted; Mimy
    replies in the chat and sends a revised quote."""
    from apps.workflow.chat import post_message

    with transaction.atomic():
        try:
            request = lock_request(reference=reference, customer=customer)
        except WorkRequest.DoesNotExist:
            return False
        quote = request.quotes.filter(revision=revision, status=Quote.Status.SENT).first()
        amendment = is_amendment(request)
        if quote is None or (request.status != S.QUOTED and not amendment):
            return False
        _set_status(quote, Quote.Status.CHANGES_REQUESTED)
        with override(request.language):
            if amendment:
                note = _("You asked for changes to the proposed change (version %(revision)s). "
                         "Your order stays as agreed for now. Ferry will reply here.")
            elif request.kind == RequestKind.FERRY:
                note = _("You asked for changes to quote version %(revision)s. Ferry will reply "
                         "here.")
            else:
                note = _("You asked for changes to quote version %(revision)s. Mimy will reply "
                         "here.")
            note = note % {"revision": quote.revision}
        if amendment:
            add_system_message(request.thread, note)
            request.events.create(actor=customer, from_status=request.status,
                                  to_status=request.status,
                                  note=f"changes requested on quote v{revision}")
        else:
            transition(request, S.DISCUSSING, actor=customer,
                       note=f"changes requested on quote v{revision}", system_message=note)
        if message.strip():
            post_message(thread=request.thread, author=customer, body=message[:4000])
        for staff in staff_recipients():
            queue_email(f"staff-quote-changes:{quote.pk}", staff, "staff_request_update", {
                "reference": request.reference, "event": "changes", "revision": quote.revision,
                "customer_name": customer.get_full_name(),
                "action_url": request.get_staff_url()})
    return True


def withdraw_live_quotes(request: WorkRequest) -> None:
    """When a request is declined or cancelled, its live quote can no longer be accepted."""
    for quote in request.quotes.filter(status__in=Quote.LIVE):
        _set_status(quote, Quote.Status.WITHDRAWN)


def expire_due_quotes(now=None) -> int:
    """Periodic: expire sent quotes past their deadline. Safe to run concurrently."""
    now = now or timezone.now()
    count = 0
    due = list(Quote.objects.filter(status=Quote.Status.SENT, valid_until__lte=now)
               .values_list("pk", "request_id"))
    for quote_pk, request_pk in due:
        with transaction.atomic():
            request = lock_request(pk=request_pk)
            quote = Quote.objects.select_for_update().get(pk=quote_pk)
            if quote.status == Quote.Status.SENT and quote.valid_until <= now:
                _expire(request, quote)
                count += 1
    return count


__all__ = [
    "AcceptResult", "LineInput", "LineKind", "QuoteError", "QuoteInput", "accept_quote",
    "can_quote", "current_quote", "expire_due_quotes", "is_amendment", "issue_quote",
    "latest_quote", "request_changes",
    "withdraw_live_quotes",
]
