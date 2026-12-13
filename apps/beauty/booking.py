"""Artist confirmation, completion and cancellation of beauty bookings, and staff calendar
blocks.

Confirmation runs in one transaction: lock the request, check the accepted quote is still the
current revision, insert the calendar reservation (service time plus travel buffers; the
database exclusion constraint rejects any overlap with another booking or block), create the
appointment and its single invoice, change status and queue the emails. Any failure rolls
everything back, so a retry is always safe.
"""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.backends.postgresql.psycopg_any import DateTimeTZRange
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l
from django.utils.translation import override

from apps.audit.models import AuditEvent
from apps.billing.invoices import issue_for_appointment, void_invoice
from apps.billing.models import Quote
from apps.notifications.outbox import customer_link, queue_email
from apps.workflow.models import RequestStatus
from apps.workflow.services import lock_request, transition

from .models import Appointment, Artist, Reservation

S = RequestStatus


class BookingError(Exception):
    pass


class BookingConflict(BookingError):
    def __init__(self, conflicts):
        super().__init__(_l("The time overlaps another booking or calendar block."))
        self.conflicts = conflicts


def conflicts_for(artist, start, end, exclude=None):
    """Active reservations overlapping [start, end) for staff to see."""
    if not artist or not start or not end:
        return []
    qs = (Reservation.objects.filter(artist=artist, is_active=True, during__overlap=(start, end))
          .select_related("appointment__enquiry__request__customer"))
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return list(qs)


def quote_conflicts(quote: Quote, artist=None):
    if not quote or not quote.starts_at:
        return []
    artist = artist or quote.request.beautyenquiry.artist or Artist.default()
    return conflicts_for(artist, quote.reserved_from, quote.reserved_until)


def _booking_email_context(request, appointment) -> dict:
    return {"reference": request.reference, "starts_at": appointment.starts_at.isoformat(),
            "ends_at": appointment.ends_at.isoformat(),
            "action_url": customer_link(request.customer, request)}


def confirm_appointment(*, reference: str, staff, http_request=None) -> Appointment:
    with transaction.atomic():
        request = lock_request(reference=reference)
        enquiry = request.beautyenquiry
        if request.status == S.CONFIRMED and hasattr(enquiry, "appointment"):
            return enquiry.appointment  # already confirmed: repeat clicks change nothing
        if request.status != S.ACCEPTED:
            raise BookingError(_l("The customer hasn't accepted the current quote."))
        quote = (Quote.objects.select_for_update(of=("self",))
                 .filter(request=request, status=Quote.Status.ACCEPTED)
                 .select_related("acceptance").first())
        latest = request.quotes.order_by("-revision").first()
        if quote is None or latest is None or quote.pk != latest.pk \
                or not hasattr(quote, "acceptance"):
            raise BookingError(_l("The accepted quote is no longer the current revision."))
        if not quote.starts_at or quote.starts_at <= timezone.now():
            raise BookingError(_l("The quoted start time has already passed. Send a revised "
                                  "quote."))
        artist = enquiry.artist or Artist.default()
        if artist is None:
            raise BookingError(_l("No active artist is set up."))
        start, end = quote.reserved_from, quote.reserved_until
        try:
            with transaction.atomic():
                reservation = Reservation.objects.create(
                    artist=artist, kind=Reservation.Kind.APPOINTMENT,
                    during=DateTimeTZRange(start, end, "[)"),
                    private_note=f"{request.reference} · {request.customer.get_full_name()}"[:200],
                    created_by=staff)
        except IntegrityError:
            raise BookingConflict(conflicts_for(artist, start, end)) from None
        appointment = Appointment.objects.create(
            enquiry=enquiry, quote=quote, artist=artist, reservation=reservation,
            starts_at=quote.starts_at, ends_at=quote.ends_at, confirmed_by=staff)
        invoice = issue_for_appointment(appointment)
        with override(request.language):
            message = _("Your booking is confirmed. Your invoice %(invoice)s is in your "
                        "account.") % {"invoice": invoice.reference}
        transition(request, S.CONFIRMED, actor=staff, note=f"quote v{quote.revision}",
                   system_message=message)
        context = _booking_email_context(request, appointment)
        queue_email(f"booking-confirmed:{appointment.pk}", request.customer,
                    "booking_confirmed", context)
        queue_email(f"invoice-issued:{invoice.pk}", request.customer, "invoice_issued", {
            "reference": request.reference, "invoice": invoice.reference,
            "total_paisa": invoice.total_paisa,
            "action_url": customer_link(request.customer, invoice)})
        AuditEvent.record(http_request, "appointment.confirmed", appointment, after={
            "reference": request.reference, "quote_revision": quote.revision,
            "starts_at": quote.starts_at.isoformat(), "reserved_from": start.isoformat(),
            "reserved_until": end.isoformat(), "invoice": invoice.reference,
            "total_paisa": invoice.total_paisa})
    return appointment


def complete_appointment(*, reference: str, staff, http_request=None) -> bool:
    with transaction.atomic():
        request = lock_request(reference=reference)
        appointment = Appointment.objects.select_for_update().filter(
            enquiry__request=request).first()
        if request.status != S.CONFIRMED or appointment is None \
                or appointment.status != Appointment.Status.CONFIRMED:
            return False
        if appointment.starts_at > timezone.now():
            return False
        appointment.status = Appointment.Status.COMPLETED
        appointment.completed_at = timezone.now()
        appointment.save(update_fields=["status", "completed_at"])
        with override(request.language):
            message = _("Thank you for choosing Mimy's Touchup! This booking is now complete.")
        transition(request, S.COMPLETED, actor=staff, note="appointment completed",
                   system_message=message)
        AuditEvent.record(http_request, "appointment.completed", appointment)
    return True


def cancel_appointment(*, reference: str, staff, reason: str = "",
                       http_request=None) -> bool:
    """Cancel a confirmed booking: free the calendar, void the invoice, tell the customer once."""
    with transaction.atomic():
        request = lock_request(reference=reference)
        appointment = Appointment.objects.select_for_update().filter(
            enquiry__request=request).first()
        if request.status != S.CONFIRMED or appointment is None \
                or appointment.status != Appointment.Status.CONFIRMED:
            return False
        now = timezone.now()
        appointment.status = Appointment.Status.CANCELLED
        appointment.cancelled_at = now
        appointment.cancel_reason = reason[:200]
        appointment.save(update_fields=["status", "cancelled_at", "cancel_reason"])
        Reservation.objects.filter(pk=appointment.reservation_id).update(is_active=False)
        for invoice in appointment.invoices.all():
            void_invoice(invoice, "appointment cancelled")
        with override(request.language):
            message = _("This booking has been cancelled.")
        transition(request, S.CANCELLED, actor=staff, note=reason[:200] or "booking cancelled",
                   system_message=message + (f"\n\n{reason}" if reason else ""))
        queue_email(f"appointment-cancelled:{appointment.pk}", request.customer,
                    "appointment_cancelled", {**_booking_email_context(request, appointment),
                                              "reason": reason[:500]})
        AuditEvent.record(http_request, "appointment.cancelled", appointment,
                          before={"status": "confirmed"},
                          after={"status": "cancelled", "reason": reason[:200]})
    return True


# --- calendar blocks -------------------------------------------------------------------------

def add_block(*, artist, start, end, note: str, staff, http_request=None) -> Reservation:
    if end <= start:
        raise BookingError(_l("The end must be after the start."))
    try:
        with transaction.atomic():
            block = Reservation.objects.create(
                artist=artist, kind=Reservation.Kind.BLOCK,
                during=DateTimeTZRange(start, end, "[)"), private_note=note[:200],
                created_by=staff)
            AuditEvent.record(http_request, "calendar.block_added", block, after={
                "from": start.isoformat(), "until": end.isoformat(), "note": note[:200]})
    except IntegrityError:
        raise BookingConflict(conflicts_for(artist, start, end)) from None
    return block


def remove_block(*, pk: int, http_request=None) -> bool:
    with transaction.atomic():
        block = Reservation.objects.select_for_update().filter(
            pk=pk, kind=Reservation.Kind.BLOCK, is_active=True).first()
        if block is None:
            return False
        block.is_active = False
        block.save(update_fields=["is_active"])
        AuditEvent.record(http_request, "calendar.block_removed", block, before={
            "from": block.during.lower.isoformat(), "until": block.during.upper.isoformat()})
    return True


def day_bounds(day):
    """Local midnight to next local midnight for a date, as aware datetimes."""
    from datetime import datetime, time

    tz = timezone.get_default_timezone()
    start = timezone.make_aware(datetime.combine(day, time.min), tz)
    return start, timezone.make_aware(datetime.combine(day + timedelta(days=1), time.min), tz)
