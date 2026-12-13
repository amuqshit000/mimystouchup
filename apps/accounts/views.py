from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, translate_url
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.billing.models import Invoice, Quote
from apps.billing.quotes import AcceptResult, accept_quote, is_amendment, request_changes
from apps.core.translation import current_language
from apps.ferry.forms import DeliveryForm
from apps.ferry.models import FerryOrder
from apps.ferry.orders import DeliveryDetails, latest_delivery_details
from apps.notifications.outbox import user_language
from apps.payments.forms import BkashSubmissionForm
from apps.payments.models import Payment
from apps.payments.services import PaymentError, submit_bkash
from apps.payments.services import customer_context as customer_payment_context
from apps.reviews.forms import ReviewForm
from apps.reviews.models import Review
from apps.reviews.services import ReviewError, can_review, submit_review
from apps.workflow.commands import CUSTOMER_CANCELLABLE, customer_cancel
from apps.workflow.models import RequestKind, RequestStatus, WorkRequest

from .forms import ProfileForm
from .models import CustomerProfile


@login_required
def overview(request):
    profile, _created = CustomerProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST)
        if form.is_valid():
            request.user.full_name = form.cleaned_data["full_name"]
            request.user.phone = form.cleaned_data["phone"]
            request.user.save(update_fields=["full_name", "phone", "is_staff", "email"])
            if "preferred_language" in form.cleaned_data:
                profile.preferred_language = form.cleaned_data["preferred_language"]
                profile.save(update_fields=["preferred_language"])
            messages.success(request, _("Your details were saved."))
            return redirect(translate_url(request.path, user_language(request.user)))
    else:
        form = ProfileForm(initial={
            "full_name": request.user.full_name,
            "phone": request.user.phone,
            "preferred_language": profile.preferred_language,
        })
    return render(request, "accounts/overview.html", {"form": form, "section": "overview"})




def _own_requests(user, kind=None):
    """Customers only ever see their own requests, whatever their role."""
    qs = WorkRequest.objects.filter(customer=user).select_related("business", "thread")
    return qs.filter(kind=kind) if kind else qs


@login_required
def enquiries(request):
    items = (_own_requests(request.user, RequestKind.BEAUTY)
             .select_related("beautyenquiry").prefetch_related("beautyenquiry__lines"))
    return render(request, "accounts/enquiries.html", {"section": "enquiries", "items": items})


@login_required
def orders(request):
    items = (_own_requests(request.user, RequestKind.FERRY)
             .select_related("ferryrequest", "ferryorder")
             .prefetch_related("ferryrequest__lines"))
    return render(request, "accounts/orders.html", {"section": "orders", "items": items})


@login_required
def request_detail(request, reference, *, delivery_form=None, payment_form=None,
                   review_form=None, status=200):
    work_request = get_object_or_404(_own_requests(request.user), reference=reference)
    return render(request, "accounts/request_detail.html", {
        **_review_context(work_request, request.user, review_form),
        "section": "enquiries" if work_request.kind == RequestKind.BEAUTY else "orders",
        "req": work_request,
        "detail": work_request.detail,
        "events": work_request.events.all(),
        "photos": work_request.photos.filter(message__isnull=True),
        "can_cancel": work_request.status in CUSTOMER_CANCELLABLE,
        **_commercial_context(work_request, delivery_form, payment_form),
    }, status=status)


def _review_context(work_request, user, form=None) -> dict:
    review = Review.objects.filter(request=work_request).first()
    eligible = can_review(work_request, user)
    if eligible and form is None:
        form = ReviewForm(initial={"rating": review.rating, "body": review.body}
                          if review else None)
    return {"review": review, "can_review": eligible, "review_form": form}


@login_required
@require_POST
def review_submit(request, reference):
    work_request = get_object_or_404(_own_requests(request.user), reference=reference)
    if not can_review(work_request, request.user):
        messages.error(request, _("You can review a booking or order once it is completed."))
        return redirect(work_request.get_absolute_url())
    form = ReviewForm(request.POST)
    if not form.is_valid():
        return request_detail(request, reference, review_form=form, status=400)
    try:
        submit_review(reference=reference, user=request.user,
                      rating=form.cleaned_data["rating"], body=form.cleaned_data["body"],
                      language=current_language(), http_request=request)
    except ReviewError:
        messages.error(request, _("You can review a booking or order once it is completed."))
    else:
        messages.success(request, _("Thank you for your review! Mimy will read it before it "
                                    "appears on the website."))
    return redirect(work_request.get_absolute_url() + "#review")


def _commercial_context(work_request, delivery_form=None, payment_form=None) -> dict:
    quotes = list(work_request.quotes.prefetch_related("lines"))
    live = next((q for q in quotes if q.is_live), None)
    enquiry = getattr(work_request, "beautyenquiry", None)
    appointment = getattr(enquiry, "appointment", None) if enquiry else None
    context = {
        "live_quote": live,
        "earlier_quotes": [q for q in quotes if q is not live],
        "can_answer_quote": (live is not None and live.status == Quote.Status.SENT
                             and work_request.status == RequestStatus.QUOTED),
        "appointment": appointment,
        "invoices": list(work_request.invoices.all()),
    }
    if work_request.kind == RequestKind.FERRY:
        context.update(_ferry_context(work_request, quotes, delivery_form, payment_form))
    return context


def _ferry_context(work_request, quotes, delivery_form, payment_form=None) -> dict:
    order = FerryOrder.objects.filter(pk=work_request.pk).prefetch_related("lines").first()
    amendment = is_amendment(work_request)
    proposed = next((q for q in quotes if q.status == Quote.Status.SENT), None)
    agreed = next((q for q in quotes if q.status == Quote.Status.ACCEPTED), None)
    can_answer = proposed is not None and (
        (amendment and order is not None and order.can_amend)
        or work_request.status == RequestStatus.QUOTED)
    if can_answer and not amendment and delivery_form is None:
        initial = {"recipient_name": work_request.customer.get_full_name(),
                   "recipient_phone": work_request.customer.phone}
        initial.update(latest_delivery_details(work_request.customer))
        delivery_form = DeliveryForm(initial=initial)
    detail = work_request.ferryrequest
    payments = customer_payment_context(order, form=payment_form) if order else {}
    return {
        **payments,
        # On a placed order the accepted agreement is shown with the order; a proposed change
        # is shown on its own.
        "live_quote": proposed if order else (proposed or agreed),
        "earlier_quotes": [q for q in quotes if q not in (proposed, agreed)]
                          + ([agreed] if order and agreed else []),
        "can_answer_quote": can_answer,
        "amendment": amendment,
        "order": order,
        "order_invoice": order.current_invoice if order else None,
        "delivery_form": delivery_form if can_answer and not amendment else None,
        "measurement_lines": [line for line in detail.lines.prefetch_related("measurements")
                              if line.measurements.all()],
        "can_cancel": work_request.status in CUSTOMER_CANCELLABLE,
    }


def _revision(request) -> int | None:
    try:
        return int(request.POST.get("revision", ""))
    except ValueError:
        return None


ACCEPT_MESSAGES = {
    AcceptResult.ACCEPTED: (messages.SUCCESS, gettext_lazy(
        "Thank you! You've accepted the quote. Mimy will confirm your booking soon.")),
    "ferry_order": (messages.SUCCESS, gettext_lazy(
        "Thank you! Your order is placed. The bKash payment details are shown below.")),
    "ferry_amended": (messages.SUCCESS, gettext_lazy(
        "Thank you! Your order has been updated with the new terms.")),
    AcceptResult.ALREADY_ACCEPTED: (messages.INFO, gettext_lazy(
        "You've already accepted this quote.")),
    AcceptResult.NOT_CURRENT: (messages.ERROR, gettext_lazy(
        "This quote has been replaced or withdrawn, so it can't be accepted. Please check the "
        "latest version.")),
    AcceptResult.EXPIRED: (messages.ERROR, gettext_lazy(
        "This quote has expired. Message Mimy and she can send a new one.")),
    AcceptResult.NOT_FOUND: (messages.ERROR, gettext_lazy("Quote not found.")),
}


@login_required
@require_POST
def quote_accept(request, reference):
    work_request = get_object_or_404(_own_requests(request.user), reference=reference)
    details = None
    if work_request.kind == RequestKind.FERRY and not is_amendment(work_request):
        form = DeliveryForm(request.POST)
        if not form.is_valid():
            return request_detail(request, reference, delivery_form=form, status=400)
        details = DeliveryDetails.from_cleaned(form.cleaned_data)
    result = accept_quote(reference=reference, customer=request.user,
                          revision=_revision(request) or 0,
                          ip_address=request.META.get("REMOTE_ADDR"), details=details,
                          http_request=request)
    anchor, key = "#quote", result
    if result == AcceptResult.ACCEPTED and work_request.kind == RequestKind.FERRY:
        anchor, key = "#order", "ferry_order" if details else "ferry_amended"
    level, text = ACCEPT_MESSAGES[key]
    messages.add_message(request, level, text)
    return redirect(reverse("account:request_detail", args=[reference]) + anchor)


@login_required
@require_POST
def payment_submit(request, reference):
    """The customer tells Ferry the bKash transaction ID of a payment they made."""
    get_object_or_404(_own_requests(request.user, RequestKind.FERRY), reference=reference)
    form = BkashSubmissionForm(request.POST)
    if form.is_valid():
        data = form.cleaned_data
        replaces = None
        if data.get("replaces"):
            replaces = Payment.objects.filter(pk=data["replaces"],
                                              order__request__customer=request.user).first()
        try:
            submit_bkash(reference=reference, customer=request.user,
                         obligation_id=data["obligation"], trx_id=data["trx_id"],
                         amount_paisa=data["amount"], sender_number=data["sender_number"],
                         replaces=replaces)
        except PaymentError as exc:
            form.add_error("trx_id", str(exc))
        else:
            messages.success(request, _("Thank you! Ferry will check your payment and confirm "
                                        "in your chat."))
            return redirect(reverse("account:request_detail", args=[reference]) + "#payments")
    return request_detail(request, reference, payment_form=form, status=400)


@login_required
@require_POST
def quote_changes(request, reference):
    get_object_or_404(_own_requests(request.user), reference=reference)
    body = request.POST.get("message", "")[:4000]
    if request_changes(reference=reference, customer=request.user,
                       revision=_revision(request) or 0, message=body):
        messages.success(request, _("Mimy has been told you'd like changes. You can add details "
                                    "in the chat."))
        return redirect("account:thread", reference=reference)
    messages.error(request, _("This quote can't be changed any more. Please check the latest "
                              "version."))
    return redirect(reverse("account:request_detail", args=[reference]) + "#quote")


@login_required
def invoices(request):
    items = Invoice.objects.filter(customer=request.user).select_related("business", "request")
    return render(request, "accounts/invoices.html", {"section": "invoices", "items": items})


@login_required
def invoice_detail(request, reference):
    invoice = get_object_or_404(Invoice.objects.filter(customer=request.user)
                                .select_related("business", "request"), reference=reference)
    return render(request, "accounts/invoice_detail.html", {
        "section": "invoices", "invoice": invoice, "lines": invoice.lines.all()})


@login_required
@require_POST
def request_cancel(request, reference):
    get_object_or_404(_own_requests(request.user), reference=reference)
    if customer_cancel(reference=reference, customer=request.user):
        messages.success(request, _("Your request has been cancelled."))
    else:
        messages.error(request, _("This request can no longer be cancelled here. Please message "
                                  "Mimy in the chat."))
    return redirect("account:request_detail", reference=reference)
