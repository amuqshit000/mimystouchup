"""Staff views for Ferry: quotes and proposed changes, the order panel, cancelling an order and
the orders list. Every view is staff_required."""

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.billing.forms import FerryQuoteForm, ferry_quote_source
from apps.billing.models import Quote
from apps.billing.quotes import QuoteError, can_quote, is_amendment, issue_quote
from apps.ferry.models import FerryOrder
from apps.ferry.orders import cancel_order
from apps.payments.forms import CashForm, FulfilmentForm, RefundForm, VerifyForm
from apps.payments.models import Payment
from apps.payments.services import (
    PaymentError,
    VerifyResult,
    advance_fulfilment,
    record_cash,
    record_refund,
    reject_payment,
    verify_payment,
)
from apps.payments.services import staff_context as staff_payment_context
from apps.workflow.models import RequestKind, WorkRequest

from .views import SECTIONS


def _ctx(**extra):
    return {"sections": SECTIONS, **extra}


def _ferry_request(reference) -> WorkRequest:
    return get_object_or_404(
        WorkRequest.objects.select_related("business", "customer", "ferryrequest"),
        reference=reference, kind=RequestKind.FERRY)


@staff_required
def ferry_quote_form(request, reference):
    work_request = _ferry_request(reference)
    if not can_quote(work_request):
        messages.error(request, _("This request can't be quoted any more."))
        return redirect("dashboard:request_detail", reference=reference)
    source = ferry_quote_source(work_request)
    if request.method == "POST":
        form = FerryQuoteForm(request.POST, source=source)
        if form.is_valid():
            try:
                quote = issue_quote(reference=reference, staff=request.user,
                                    data=form.quote_input, http_request=request)
            except QuoteError:
                messages.error(request, _("This request can't be quoted any more."))
            else:
                messages.success(request, _("Quote version %(revision)s sent to the customer.")
                                 % {"revision": quote.revision})
            return redirect("dashboard:request_detail", reference=reference)
    else:
        form = FerryQuoteForm(source=source)
    detail = work_request.ferryrequest
    return render(request, "dashboard/ferry_quote_form.html", _ctx(
        req=work_request, detail=detail, form=form, amendment=is_amendment(work_request),
        order=FerryOrder.objects.filter(pk=work_request.pk).first(),
        measurement_lines=[line for line in detail.lines.prefetch_related("measurements")
                           if line.measurements.all()]))


class CancelOrderForm(forms.Form):
    reason = forms.CharField(label=gettext_lazy("Message to the customer"), required=False,
                             max_length=500, widget=forms.Textarea(attrs={"rows": 3}))


@staff_required
@require_POST
def order_action(request, reference):
    work_request = _ferry_request(reference)
    action = request.POST.get("action")
    if action in ("fulfil", "cash", "refund"):
        _payment_action(request, reference, action)
        return redirect(reverse("dashboard:request_detail", args=[reference]) + "#order")
    if action == "cancel":
        form = CancelOrderForm(request.POST)
        reason = form.cleaned_data["reason"] if form.is_valid() else ""
        if cancel_order(reference=reference, staff=request.user, reason=reason,
                        http_request=request):
            messages.success(request, _("Order cancelled and the customer notified."))
        else:
            messages.error(request, _("This order can't be cancelled here any more."))
    return redirect("dashboard:request_detail", reference=work_request.reference)


def _payment_action(request, reference, action) -> None:
    try:
        if action == "fulfil":
            form = FulfilmentForm(request.POST)
            form.is_valid()
            data = form.cleaned_data
            if form.errors:
                raise PaymentError(" ".join(e for errs in form.errors.values() for e in errs))
            advance_fulfilment(reference=reference, staff=request.user,
                               step=request.POST.get("step", ""),
                               carrier=data.get("carrier", ""),
                               tracking_number=data.get("tracking_number", ""),
                               tracking_url=data.get("tracking_url", ""), http_request=request)
            messages.success(request, _("Order updated and the customer told in the chat."))
        elif action == "cash":
            form = CashForm(request.POST)
            if not form.is_valid():
                raise PaymentError(_("Enter the amount collected."))
            record_cash(reference=reference, staff=request.user,
                        amount_paisa=form.cleaned_data["amount"],
                        courier=form.cleaned_data["courier"], note=form.cleaned_data["note"],
                        http_request=request)
            messages.success(request, _("Cash recorded. Reconcile it once the courier has paid "
                                        "you."))
        elif action == "refund":
            form = RefundForm(request.POST)
            if not form.is_valid():
                raise PaymentError(_("Enter the amount refunded."))
            data = form.cleaned_data
            record_refund(reference=reference, staff=request.user,
                          amount_paisa=data["amount"], method=data["method"],
                          refund_ref=data["reference"], note=data["note"],
                          http_request=request)
            messages.success(request, _("Refund recorded."))
    except PaymentError as exc:
        messages.error(request, str(exc))


VERIFY_MESSAGES = {
    VerifyResult.VERIFIED: (messages.SUCCESS, gettext_lazy(
        "Payment verified. The customer has been told.")),
    VerifyResult.ALREADY_VERIFIED: (messages.INFO, gettext_lazy(
        "This payment was already verified.")),
    VerifyResult.REJECTED_BEFORE: (messages.ERROR, gettext_lazy(
        "This payment was already rejected. The customer can send a corrected ID.")),
    VerifyResult.DUPLICATE: (messages.ERROR, gettext_lazy(
        "This transaction ID is already verified for another payment, so it can't count "
        "twice. Reject it.")),
}


@staff_required
@require_POST
def payment_action(request, pk):
    payment = get_object_or_404(Payment.objects.select_related("order__request"), pk=pk)
    reference = payment.order.request.reference
    if request.POST.get("action") == "verify":
        level, text = VERIFY_MESSAGES[verify_payment(payment_id=pk, staff=request.user,
                                                     http_request=request)]
        messages.add_message(request, level, text)
    elif request.POST.get("action") == "reject":
        form = VerifyForm(request.POST)
        reason = form.cleaned_data["reason"] if form.is_valid() else ""
        if reject_payment(payment_id=pk, staff=request.user, reason=reason,
                          http_request=request):
            messages.success(request, _("Payment rejected. The customer can send a corrected "
                                        "transaction ID."))
        else:
            messages.error(request, _("This payment has already been reviewed."))
    target = request.POST.get("next")
    if target == "payments":
        return redirect("dashboard:payments")
    return redirect(reverse("dashboard:request_detail", args=[reference]) + "#payments")


@staff_required
def payment_list(request):
    pending = list(Payment.objects.filter(status=Payment.Status.PENDING)
                   .select_related("order__request", "order__request__customer")
                   .order_by("submitted_at"))
    recent = list(Payment.objects.exclude(status=Payment.Status.PENDING)
                  .select_related("order__request", "reviewed_by")
                  .order_by("-reviewed_at")[:30])
    awaiting_cod = list(FerryOrder.objects.filter(
        status=FerryOrder.Status.PLACED, payment_method="cod",
        fulfilment_status__in=["dispatched", "delivered"])
        .exclude(payment_status=FerryOrder.PaymentStatus.PAID)
        .select_related("request"))
    return render(request, "dashboard/payments.html", _ctx(
        pending=pending, recent=recent, awaiting_cod=awaiting_cod, verify_form=VerifyForm()))


def ferry_context(work_request: WorkRequest) -> dict:
    """Quote and order panel data for the staff request page (Ferry)."""
    if work_request.kind != RequestKind.FERRY or not hasattr(work_request, "ferryrequest"):
        return {}
    quotes = list(work_request.quotes.prefetch_related("lines").select_related("acceptance"))
    order = FerryOrder.objects.filter(pk=work_request.pk).prefetch_related("lines").first()
    detail = work_request.ferryrequest
    return {
        "quotes": quotes,
        "proposed_quote": next((q for q in quotes if q.status == Quote.Status.SENT), None),
        "agreed_quote": next((q for q in quotes if q.status == Quote.Status.ACCEPTED), None),
        "order": order,
        "invoice": order.current_invoice if order else None,
        "can_quote": can_quote(work_request),
        "amendment": is_amendment(work_request),
        "can_cancel_order": bool(order and order.can_amend
                                 and work_request.status == "confirmed"),
        "cancel_order_form": CancelOrderForm(),
        "measurement_lines": [line for line in detail.lines.prefetch_related("measurements")
                              if line.measurements.all()],
        **(staff_payment_context(order) if order else {}),
    }


ORDER_FILTERS = {
    "open": Q(status=FerryOrder.Status.PLACED),
    "awaiting": Q(status=FerryOrder.Status.PLACED,
                  payment_status=FerryOrder.PaymentStatus.AWAITING),
    "cancelled": Q(status=FerryOrder.Status.CANCELLED),
    "all": Q(),
}


@staff_required
def order_list(request):
    show = request.GET.get("show", "open")
    if show not in ORDER_FILTERS:
        show = "open"
    orders = (FerryOrder.objects.filter(ORDER_FILTERS[show])
              .select_related("request", "request__customer"))
    query = request.GET.get("q", "").strip()[:100]
    if query:
        orders = orders.filter(Q(request__reference__icontains=query)
                               | Q(recipient_name__icontains=query)
                               | Q(recipient_phone__icontains=query)
                               | Q(request__customer__email__icontains=query))
    orders = list(orders[:200])
    return render(request, "dashboard/orders.html", _ctx(
        orders=orders, show=show, query=query, filters=[
            ("open", _("Open")), ("awaiting", _("Payment required")),
            ("cancelled", _("Cancelled")), ("all", _("All"))]))
