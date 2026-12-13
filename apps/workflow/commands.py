"""Status commands shared by both businesses. Each one locks the request row, checks the
state machine, records history and queues exactly one notification per event."""

from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.audit.models import AuditEvent
from apps.notifications.outbox import customer_link, queue_email

from .models import RequestStatus
from .services import InvalidTransition, can_transition, lock_request
from .services import transition as _transition

S = RequestStatus

CUSTOMER_CANCELLABLE = {S.RECEIVED, S.DISCUSSING, S.QUOTED, S.ACCEPTED, S.EXPIRED}


def _withdraw_quotes(request):
    from apps.billing.quotes import withdraw_live_quotes

    withdraw_live_quotes(request)


def _notify_status(request, status, reason=""):
    queue_email(f"request-status:{request.pk}:{status}", request.customer, "request_status", {
        "reference": request.reference, "status": status, "reason": reason,
        "action_url": customer_link(request.customer, request)})


def customer_cancel(*, reference: str, customer) -> bool:
    """Customer withdraws before Mimy confirms. Returns False if no longer possible."""
    with transaction.atomic():
        request = lock_request(reference=reference, customer=customer)
        if request.status not in CUSTOMER_CANCELLABLE or not can_transition(request, S.CANCELLED):
            return False
        with override(request.language):
            note = _("The customer cancelled this request.")
        _transition(request, S.CANCELLED, actor=customer, note="cancelled by customer",
                    system_message=note)
        _withdraw_quotes(request)
        _notify_status(request, S.CANCELLED)
    return True


def staff_start_discussion(*, reference: str, staff) -> bool:
    with transaction.atomic():
        request = lock_request(reference=reference)
        if request.status != S.RECEIVED:
            return False
        _transition(request, S.DISCUSSING, actor=staff, note="reviewing")
    return True


def staff_decline(*, reference: str, staff, reason: str, request_obj=None) -> bool:
    with transaction.atomic():
        request = lock_request(reference=reference)
        try:
            with override(request.language):
                note = _("Mimy has declined this request.")
            _transition(request, S.DECLINED, actor=staff, note=reason[:200],
                        system_message=note + (f"\n\n{reason}" if reason else ""))
        except InvalidTransition:
            return False
        _withdraw_quotes(request)
        if request_obj is not None:
            AuditEvent.record(request_obj, "request.declined", request,
                              before={}, after={"reason": reason[:200]})
        _notify_status(request, S.DECLINED, reason)
    return True
