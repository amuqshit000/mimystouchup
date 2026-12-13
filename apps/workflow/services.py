"""Commands on work requests. Every state change goes through here, inside a transaction, with the
request row locked, so concurrent clicks and retries can't produce inconsistent states."""

from collections.abc import Callable

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import (
    Message,
    ReferenceCounter,
    RequestEvent,
    RequestKind,
    RequestStatus,
    Thread,
    WorkRequest,
)

S = RequestStatus

# Beauty state machine from SYSTEM_DESIGN_DIAGRAMS.md section 6, plus customer cancellation
# before confirmation (the diagram only shows Confirmed -> Cancelled; a client withdrawing
# earlier is recorded as Cancelled rather than Declined, which means the artist said no).
BEAUTY_TRANSITIONS: dict[str, set[str]] = {
    S.RECEIVED: {S.DISCUSSING, S.QUOTED, S.DECLINED, S.CANCELLED},
    S.DISCUSSING: {S.QUOTED, S.DECLINED, S.CANCELLED},
    S.QUOTED: {S.DISCUSSING, S.QUOTED, S.ACCEPTED, S.EXPIRED, S.DECLINED, S.CANCELLED},
    S.ACCEPTED: {S.DISCUSSING, S.QUOTED, S.CONFIRMED, S.DECLINED, S.CANCELLED},
    S.CONFIRMED: {S.COMPLETED, S.CANCELLED},
    S.EXPIRED: {S.DISCUSSING, S.QUOTED},
    S.COMPLETED: set(),
    S.DECLINED: set(),
    S.CANCELLED: set(),
}
# Ferry requests follow the same discussion/quote path; "confirmed" means an order was placed
# (accepting a custom quote places it at once). A website checkout goes straight from
# received to an order placed; "completed" means delivered and paid.
FERRY_TRANSITIONS: dict[str, set[str]] = {
    **BEAUTY_TRANSITIONS,
    S.RECEIVED: BEAUTY_TRANSITIONS[S.RECEIVED] | {S.CONFIRMED},
}

TRANSITIONS = {RequestKind.BEAUTY: BEAUTY_TRANSITIONS, RequestKind.FERRY: FERRY_TRANSITIONS}

REFERENCE_PREFIX = {RequestKind.BEAUTY: "MT", RequestKind.FERRY: "FR"}


class InvalidTransition(Exception):
    pass


def next_reference(prefix: str) -> str:
    """MT-2026-00001. Allocated under a row lock; must run inside a transaction."""
    year = timezone.localdate().year
    scope = f"{prefix}-{year}"
    counter, _ = ReferenceCounter.objects.select_for_update().get_or_create(scope=scope)
    ReferenceCounter.objects.filter(pk=counter.pk).update(value=F("value") + 1)
    counter.refresh_from_db(fields=["value"])
    return f"{scope}-{counter.value:05d}"


def can_transition(request: WorkRequest, to_status: str) -> bool:
    return to_status in TRANSITIONS[request.kind].get(request.status, set())


def transition(request: WorkRequest, to_status: str, *, actor=None, note: str = "",
               system_message: str = "") -> WorkRequest:
    """Change status. Caller must hold the row lock (lock_request) inside a transaction."""
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("transition() must run inside transaction.atomic()")
    if not can_transition(request, to_status):
        raise InvalidTransition(f"{request.reference}: {request.status} -> {to_status}")
    from_status = request.status
    request.status = to_status
    request.status_changed_at = timezone.now()
    request.save(update_fields=["status", "status_changed_at", "updated_at"])
    RequestEvent.objects.create(request=request, actor=actor, from_status=from_status,
                                to_status=to_status, note=note[:200])
    if system_message:
        add_system_message(request.thread, system_message)
    return request


def lock_request(**lookup) -> WorkRequest:
    return WorkRequest.objects.select_for_update().get(**lookup)


def add_system_message(thread: Thread, body: str) -> Message:
    message = Message.objects.create(thread=thread, sender=Message.Sender.SYSTEM, body=body)
    Thread.objects.filter(pk=thread.pk).update(last_message_at=message.created_at)
    return message


def create_request(*, kind: str, business, customer, submission_key, language: str,
                   build_detail: Callable[[WorkRequest], object],
                   on_created: Callable[[WorkRequest], None] | None = None,
                   ) -> tuple[WorkRequest, bool]:
    """Create request + typed detail + thread + first event atomically, once per submission key.

    Returns (request, created). A repeated submission returns the original request untouched.
    """
    existing = WorkRequest.objects.filter(customer=customer, submission_key=submission_key).first()
    if existing:
        return existing, False
    try:
        with transaction.atomic():
            request = WorkRequest.objects.create(
                reference=next_reference(REFERENCE_PREFIX[kind]),
                kind=kind, business=business, customer=customer,
                submission_key=submission_key, language=language,
            )
            build_detail(request)
            Thread.objects.create(request=request, last_message_at=timezone.now())
            RequestEvent.objects.create(request=request, actor=customer,
                                        to_status=RequestStatus.RECEIVED)
            if on_created:
                on_created(request)
    except IntegrityError:
        # A concurrent duplicate submission won the race; return its request.
        existing = WorkRequest.objects.filter(customer=customer,
                                              submission_key=submission_key).first()
        if existing:
            return existing, False
        raise
    return request, True


def requests_visible_to(user):
    """Server-side ownership rule for every private read."""
    qs = WorkRequest.objects.select_related("business", "customer")
    if not user.is_authenticated:
        return qs.none()
    if user.is_business_staff:
        return qs
    return qs.filter(customer=user)
