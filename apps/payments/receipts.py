"""Money received for beauty bookings, recorded by staff against the booking's invoice."""

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.audit.models import AuditEvent
from apps.billing.models import Invoice

from .models import BookingReceipt, Payment
from .services import PaymentError, normalise_reference


def received_for(invoice: Invoice) -> int:
    return (invoice.receipts.filter(voided_at__isnull=True)
            .aggregate(total=Sum("amount_paisa"))["total"] or 0)


def record_receipt(*, invoice_reference: str, staff, amount_paisa: int, method: str,
                   received_on, reference: str = "", note: str = "",
                   http_request=None) -> BookingReceipt:
    reference = normalise_reference(reference) if reference else ""
    if received_on > timezone.localdate():
        raise PaymentError(_("The date can't be in the future."))
    with transaction.atomic():
        invoice = Invoice.objects.select_for_update().filter(reference=invoice_reference).first()
        if invoice is None or invoice.is_ferry:
            raise PaymentError(_("Ferry payments are checked on the Payments page."))
        if invoice.status != Invoice.Status.ISSUED:
            raise PaymentError(_("This invoice is cancelled."))
        if amount_paisa <= 0 or amount_paisa > invoice.total_paisa - received_for(invoice):
            raise PaymentError(_("The amount is more than the balance due."))
        if reference and (
                BookingReceipt.objects.filter(method=method, reference=reference,
                                              voided_at__isnull=True).exists()
                or Payment.objects.filter(reference=reference,
                                          status__in=["pending", "verified"]).exists()):
            raise PaymentError(_("This transaction ID has already been recorded."))
        receipt = BookingReceipt.objects.create(
            invoice=invoice, amount_paisa=amount_paisa, method=method, received_on=received_on,
            reference=reference, note=note.strip()[:300], recorded_by=staff)
        AuditEvent.record(http_request, "receipt.recorded", receipt, before={}, after={
            "invoice": invoice.reference, "amount_paisa": amount_paisa, "method": method,
            "received_on": received_on.isoformat()})
    return receipt


def void_receipt(*, receipt_id: int, staff, reason: str, http_request=None) -> bool:
    with transaction.atomic():
        receipt = BookingReceipt.objects.select_for_update().filter(pk=receipt_id).first()
        if receipt is None or receipt.is_void:
            return False
        receipt.voided_at, receipt.voided_by = timezone.now(), staff
        receipt.void_reason = reason.strip()[:200]
        receipt.save(update_fields=["voided_at", "voided_by", "void_reason"])
        AuditEvent.record(http_request, "receipt.voided", receipt,
                          before={"amount_paisa": receipt.amount_paisa},
                          after={"reason": receipt.void_reason})
    return True
