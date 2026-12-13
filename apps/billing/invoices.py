"""Issue and void invoices. An invoice is a snapshot: later edits to the business, customer,
services or quote never change an issued document."""

from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.core.translation import translated
from apps.workflow.services import next_reference

from .models import Invoice, InvoiceLine, LineKind

INVOICE_PREFIX = {"touchup": "INV-MT", "ferry": "INV-FR"}


def _beauty_location(enquiry, business, language: str) -> str:
    with override(language):
        if enquiry.location == enquiry.Location.TRAVEL:
            parts = [translated(enquiry.travel_area, "name", language) if enquiry.travel_area
                     else "", enquiry.venue_name, " ".join(enquiry.venue_address.split())]
            return " · ".join(p for p in parts if p)[:600]
        address = translated(business, "address", language)
        studio = _("In the studio")
        return f"{studio} · {address}"[:600] if address else studio


def issue_for_appointment(appointment) -> Invoice:
    """The one initial invoice for a confirmed appointment (call inside its transaction)."""
    existing = appointment.invoices.filter(amends__isnull=True).first()
    if existing:
        return existing
    enquiry = appointment.enquiry
    request = enquiry.request
    quote = appointment.quote
    business = request.business
    customer = request.customer
    invoice = Invoice.objects.create(
        reference=next_reference(INVOICE_PREFIX.get(business.slug, "INV")),
        business=business, customer=customer, request=request, appointment=appointment,
        quote=quote,
        business_name_en=business.name_en, business_name_bn=business.name_bn,
        business_address_en=business.address_en, business_address_bn=business.address_bn,
        business_phone=business.contact_phone, business_email=business.contact_email,
        customer_name=customer.get_full_name() or customer.email,
        customer_email=customer.email,
        customer_phone=enquiry.contact_phone or (customer.phone.as_e164 if customer.phone
                                                 else ""),
        starts_at=appointment.starts_at, ends_at=appointment.ends_at,
        location_en=_beauty_location(enquiry, business, "en"),
        location_bn=_beauty_location(enquiry, business, "bn"),
        subtotal_paisa=quote.subtotal_paisa, discount_paisa=quote.discount_paisa,
        tax_paisa=0, total_paisa=quote.total_paisa,
    )
    InvoiceLine.objects.bulk_create([
        InvoiceLine(invoice=invoice, kind=line.kind, description_en=line.description_en,
                    description_bn=line.description_bn, quantity=line.quantity,
                    unit_price_paisa=line.unit_price_paisa, amount_paisa=line.amount_paisa,
                    sort_order=line.sort_order)
        for line in quote.lines.all()
    ])
    return invoice


def _delivery_location(order, language: str) -> str:
    area = translated(order, "delivery_area", language)
    parts = [order.recipient_name, order.recipient_phone, " ".join(order.address.split()),
             order.district, area]
    return " · ".join(p for p in parts if p)[:600]


def issue_for_order(order, *, amends: Invoice | None = None) -> Invoice:
    """The invoice for a placed Ferry order, or an amended one replacing `amends` after an
    accepted change. Call inside the order's transaction."""
    from apps.ferry.orders import payment_terms

    if amends is None:
        existing = order.invoices.filter(amends__isnull=True).first()
        if existing:
            return existing
    request = order.request
    business = request.business
    customer = request.customer
    lines = list(order.lines.all())
    items = [(line.kind if line.kind in (LineKind.GARMENT, LineKind.OTHER) else LineKind.GARMENT,
              line.description_en + (f" ({line.options_en})" if line.options_en else ""),
              line.description_bn + (f" ({line.options_bn})" if line.options_bn else ""),
              line.quantity, line.unit_price_paisa, line.amount_paisa) for line in lines]
    if order.delivery_fee_paisa:
        items.append((LineKind.DELIVERY,
                      f"Delivery ({order.delivery_area_en})" if order.delivery_area_en
                      else "Delivery",
                      f"ডেলিভারি ({order.delivery_area_bn})" if order.delivery_area_bn
                      else "ডেলিভারি",
                      1, order.delivery_fee_paisa, order.delivery_fee_paisa))
    subtotal = sum(item[5] for item in items)
    invoice = Invoice.objects.create(
        reference=next_reference(INVOICE_PREFIX.get(business.slug, "INV")),
        business=business, customer=customer, request=request, order=order,
        quote=order.quote, amends=amends,
        business_name_en=business.name_en, business_name_bn=business.name_bn,
        business_address_en=business.address_en, business_address_bn=business.address_bn,
        business_phone=business.contact_phone, business_email=business.contact_email,
        customer_name=customer.get_full_name() or customer.email,
        customer_email=customer.email, customer_phone=order.recipient_phone,
        location_en=_delivery_location(order, "en"), location_bn=_delivery_location(order, "bn"),
        subtotal_paisa=subtotal, discount_paisa=order.discount_paisa, tax_paisa=0,
        total_paisa=subtotal - order.discount_paisa,
        payment_terms_en=payment_terms(order, "en")[:300],
        payment_terms_bn=payment_terms(order, "bn")[:300],
    )
    InvoiceLine.objects.bulk_create([
        InvoiceLine(invoice=invoice, kind=kind, description_en=en[:200], description_bn=bn[:200],
                    quantity=qty, unit_price_paisa=unit, amount_paisa=amount, sort_order=n)
        for n, (kind, en, bn, qty, unit, amount) in enumerate(items)
    ])
    return invoice


def void_invoice(invoice: Invoice, reason: str) -> None:
    if invoice.status == Invoice.Status.VOID:
        return
    invoice.status = Invoice.Status.VOID
    invoice.voided_at = timezone.now()
    invoice.void_reason = reason[:200]
    invoice.save(update_fields=["status", "voided_at", "void_reason"])


def invoices_visible_to(user):
    """Ownership rule for every invoice read: customers see only their own."""
    qs = Invoice.objects.select_related("business", "request")
    if not user.is_authenticated:
        return qs.none()
    if user.is_business_staff:
        return qs
    return qs.filter(customer=user)
