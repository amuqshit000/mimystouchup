"""Saving a cart as a Ferry request (FR-2026-00001) and the summary shared on WhatsApp or
Messenger.

The shared summary is built only from the request's snapshot: product names, chosen options,
quantities, prices, the delivery *area* and the reference. It never includes the customer's
name, phone, email, address, measurements or links to private photos, because the text leaves
the website and can be forwarded.
"""

import hashlib
import json
import uuid
from urllib.parse import quote

from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.core.models import Business
from apps.core.money import format_bdt, localize_digits
from apps.core.translation import translated
from apps.notifications.outbox import customer_link, queue_email, staff_recipients
from apps.workflow.models import RequestKind
from apps.workflow.photos import store_photo
from apps.workflow.services import add_system_message, create_request

from .cart import PricedCart
from .models import FerryRequest, FerryRequestLine, Measurement

SUBMISSION_NAMESPACE = uuid.UUID("6f1d2a3e-6b2c-4d7e-9a51-1c0f3a5b7e10")


class ShareError(Exception):
    pass


def cart_signature(priced: PricedCart, user) -> uuid.UUID:
    """The same cart contents, shared again, map to the same request (no duplicates)."""
    payload = json.dumps({
        "user": user.pk, "cart": priced.cart.pk,
        "zone": priced.zone.pk if priced.zone else None,
        "lines": [[p.product.pk, p.line.options_key, p.line.quantity, p.unit_price_paisa]
                  for p in priced.ok_lines],
    }, sort_keys=True)
    return uuid.uuid5(SUBMISSION_NAMESPACE, hashlib.sha256(payload.encode()).hexdigest())


def snapshot_request(request, priced: PricedCart, *, channel: str, notes: str = ""):
    """Create the FerryRequest and its line snapshot for a new work request."""
    detail = FerryRequest.objects.create(
        request=request, channel=channel, delivery_zone=priced.zone,
        delivery_area_en=priced.zone.name_en, delivery_area_bn=priced.zone.name_bn,
        subtotal_paisa=priced.subtotal_paisa, delivery_fee_paisa=priced.delivery_fee_paisa,
        total_paisa=priced.total_paisa, has_estimates=priced.has_estimates, notes=notes)
    lines = FerryRequestLine.objects.bulk_create([
        FerryRequestLine(
            ferry_request=detail, product=p.product,
            product_name_en=p.product.name_en, product_name_bn=p.product.name_bn,
            options_en=p.options_label("en"), options_bn=p.options_label("bn"),
            option_value_ids=sorted(v.pk for v in p.values), quantity=p.line.quantity,
            unit_price_paisa=p.unit_price_paisa, line_total_paisa=p.total_paisa,
            price_is_starting=p.product.price_is_starting,
            requires_measurements=p.product.requires_measurements)
        for p in priced.ok_lines
    ])
    return detail, lines


def _check_cart(priced: PricedCart) -> None:
    if not priced.ok_lines:
        raise ShareError(_("Your cart is empty."))
    if priced.has_problems:
        raise ShareError(_("Please remove the items that are no longer available first."))
    if priced.zone is None:
        raise ShareError(_("Please choose your delivery area first."))


def _notify_new_request(request, user, business, total_paisa) -> None:
    queue_email(f"ferry-request-received:{request.pk}", user, "ferry_request_received", {
        "reference": request.reference, "total_paisa": total_paisa,
        "action_url": customer_link(user, request)})
    for staff in staff_recipients():
        queue_email(f"staff-new-request:{request.pk}", staff, "staff_new_request", {
            "reference": request.reference, "customer_name": user.get_full_name(),
            "business": business.name_en, "action_url": request.get_staff_url()})


def save_cart_as_request(*, user, priced: PricedCart, channel: str, language: str):
    """Returns (work_request, created)."""
    _check_cart(priced)
    business = Business.objects.get(slug=Business.Slug.FERRY)

    def build(request):
        snapshot_request(request, priced, channel=channel)

    def after(request):
        with override(language):
            channel_label = str(FerryRequest.Channel(channel).label)
            add_system_message(request.thread, _(
                "Thank you! Your cart was saved as request %(ref)s and shared via %(channel)s. "
                "Mimy will confirm availability and the final price, here or in that app.")
                % {"ref": request.reference, "channel": channel_label})
        _notify_new_request(request, user, business, priced.total_paisa)

    return create_request(kind=RequestKind.FERRY, business=business, customer=user,
                          submission_key=cart_signature(priced, user), language=language,
                          build_detail=build, on_created=after)


def submit_quote_request(*, user, priced: PricedCart, measurements: dict, notes: str,
                         photos: list, submission_key, language: str):
    """Ask Ferry for a quote on the website: the cart with private measurements and reference
    photos. measurements maps cart line id -> [(MeasurementField, Decimal value)].
    Returns (work_request, created); the cart is emptied once the request exists."""
    _check_cart(priced)
    business = Business.objects.get(slug=Business.Slug.FERRY)

    def build(request):
        _detail, lines = snapshot_request(request, priced, channel=FerryRequest.Channel.WEBSITE,
                                          notes=notes.strip())
        rows = []
        for priced_line, line in zip(priced.ok_lines, lines, strict=True):
            for field, value in measurements.get(priced_line.line.pk, []):
                rows.append(Measurement(line=line, field=field, label_en=field.label_en,
                                        label_bn=field.label_bn, unit=field.unit, value=value))
        Measurement.objects.bulk_create(rows)
        for processed in photos:
            store_photo(request=request, processed=processed, uploaded_by=user,
                        purpose="reference")

    def after(request):
        with override(language):
            add_system_message(request.thread, _(
                "Thank you! Your request %(ref)s has been received. Ferry will check the "
                "details and send you a quote with the final price, delivery and timing here.")
                % {"ref": request.reference})
        _notify_new_request(request, user, business, priced.total_paisa)
        priced.cart.lines.all().delete()

    return create_request(kind=RequestKind.FERRY, business=business, customer=user,
                          submission_key=submission_key, language=language,
                          build_detail=build, on_created=after)


def share_summary(ferry_request: FerryRequest, language: str) -> str:
    """Plain text for WhatsApp / Messenger. Safe to forward: see the module docstring."""
    reference = ferry_request.request.reference
    with override(language):
        out = [_("Hello Ferry! I'd like to order these (website reference %(ref)s):")
               % {"ref": reference}, ""]
        for n, line in enumerate(ferry_request.lines.all(), start=1):
            name = translated(line, "product_name", language)
            options = translated(line, "options", language)
            price = format_bdt(line.line_total_paisa, language)
            if line.price_is_starting:
                price = _("from %(price)s") % {"price": price}
            item = f"{localize_digits(n, language)}. {name}"
            if options:
                item += f" ({options})"
            out.append(f"{item} × {localize_digits(line.quantity, language)}: {price}")
        out.append("")
        area = translated(ferry_request, "delivery_area", language)
        out.append(_("Delivery (%(area)s): %(fee)s") % {
            "area": area, "fee": format_bdt(ferry_request.delivery_fee_paisa, language)})
        total = format_bdt(ferry_request.total_paisa, language)
        if ferry_request.has_estimates:
            out.append(_("Estimated total: %(total)s (final price to be confirmed)")
                       % {"total": total})
        else:
            out.append(_("Total: %(total)s") % {"total": total})
        out.append(_("Reference: %(ref)s") % {"ref": reference})
    return "\n".join(out)


def whatsapp_link(business: Business, text: str) -> str:
    if not business or not business.whatsapp_number:
        return ""
    return f"https://wa.me/{business.whatsapp_number}?text={quote(text)}"
