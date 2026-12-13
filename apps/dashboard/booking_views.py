"""Staff quotes, booking confirmation, calendar and invoices. Every view is staff_required."""

import calendar as pycalendar
from collections import defaultdict
from datetime import date, datetime, timedelta

from django import forms
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.beauty.booking import (
    BookingConflict,
    BookingError,
    add_block,
    cancel_appointment,
    complete_appointment,
    confirm_appointment,
    day_bounds,
    remove_block,
)
from apps.beauty.models import Appointment, Artist, Reservation
from apps.billing.forms import BeautyQuoteForm
from apps.billing.invoices import invoices_visible_to
from apps.billing.models import Invoice
from apps.billing.quotes import QUOTABLE, QuoteError, issue_quote, latest_quote
from apps.payments.forms import ReceiptForm
from apps.payments.receipts import record_receipt, void_receipt
from apps.payments.services import PaymentError
from apps.workflow.models import RequestKind, RequestStatus, WorkRequest

from .views import SECTIONS


def _ctx(**extra):
    return {"sections": SECTIONS, **extra}


def _beauty_request(reference) -> WorkRequest:
    return get_object_or_404(
        WorkRequest.objects.select_related("business", "customer", "beautyenquiry"),
        reference=reference, kind=RequestKind.BEAUTY)


@staff_required
def quote_form(request, reference):
    if WorkRequest.objects.filter(reference=reference, kind=RequestKind.FERRY).exists():
        from .order_views import ferry_quote_form

        return ferry_quote_form(request, reference)
    work_request = _beauty_request(reference)
    enquiry = work_request.beautyenquiry
    if work_request.status not in QUOTABLE:
        messages.error(request, _("This request can't be quoted any more."))
        return redirect("dashboard:request_detail", reference=reference)
    previous = latest_quote(work_request)
    if request.method == "POST":
        form = BeautyQuoteForm(request.POST, enquiry=enquiry)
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
        form = BeautyQuoteForm(enquiry=enquiry, initial=_initial_from(previous, enquiry))
    return render(request, "dashboard/quote_form.html", _ctx(
        req=work_request, detail=enquiry, form=form, previous=previous,
        conflicts=getattr(form, "conflicts", [])))


def _initial_from(previous, enquiry) -> dict:
    """A revision starts from the previous one's terms."""
    if previous is None:
        return {}
    initial = {"note": ""}
    if previous.starts_at:
        local_start = timezone.localtime(previous.starts_at)
        initial.update(service_date=local_start.date(), start_time=local_start.time(),
                       end_time=timezone.localtime(previous.ends_at).time(),
                       travel_before=previous.travel_before_minutes,
                       travel_after=previous.travel_after_minutes)
    initial["discount"] = previous.discount_paisa // 100
    by_service = {line.service_id: line for line in previous.lines.all() if line.service_id}
    extras = [line for line in previous.lines.all() if line.kind == "other"]
    for line in enquiry.lines.all():
        old = by_service.get(line.service_id)
        initial[f"qty_{line.pk}"] = old.quantity if old else 0
        if old:
            initial[f"price_{line.pk}"] = old.unit_price_paisa // 100
    for n, line in enumerate(extras[:3], start=1):
        initial.update({f"extra_desc_{n}": line.description_en, f"extra_qty_{n}": line.quantity,
                        f"extra_price_{n}": line.unit_price_paisa // 100})
    travel = next((line for line in previous.lines.all() if line.kind == "travel"), None)
    initial["travel_fee"] = travel.unit_price_paisa // 100 if travel else 0
    return initial


class CancelBookingForm(forms.Form):
    reason = forms.CharField(label=gettext_lazy("Message to the customer"),
                             required=False, max_length=500,
                             widget=forms.Textarea(attrs={"rows": 3}))


@staff_required
@require_POST
def booking_action(request, reference):
    work_request = _beauty_request(reference)
    action = request.POST.get("action")
    if action == "confirm":
        try:
            confirm_appointment(reference=reference, staff=request.user, http_request=request)
        except BookingConflict:
            messages.error(request, _("Couldn't confirm: the time now overlaps another booking "
                                      "or block. Remove the block or send a revised quote with a "
                                      "new time."))
        except BookingError as exc:
            messages.error(request, _("Couldn't confirm: %(reason)s") % {"reason": exc})
        else:
            messages.success(request, _("Booking confirmed and invoice sent."))
    elif action == "complete":
        if complete_appointment(reference=reference, staff=request.user, http_request=request):
            messages.success(request, _("Marked as completed."))
        else:
            messages.error(request, _("This booking can be completed once its start time has "
                                      "passed."))
    elif action == "cancel":
        form = CancelBookingForm(request.POST)
        reason = form.cleaned_data["reason"] if form.is_valid() else ""
        if cancel_appointment(reference=reference, staff=request.user, reason=reason,
                              http_request=request):
            messages.success(request, _("Booking cancelled. The calendar time is free again."))
        else:
            messages.error(request, _("That action isn't possible for this request any more."))
    else:
        raise Http404
    return redirect("dashboard:request_detail", reference=work_request.reference)


# --- calendar --------------------------------------------------------------------------------

class BlockForm(forms.Form):
    start_date = forms.DateField(label=gettext_lazy("From"),
                                 widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    end_date = forms.DateField(label=gettext_lazy("To"), required=False,
                               widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                               help_text=gettext_lazy("For blocks over several days."))
    all_day = forms.BooleanField(label=gettext_lazy("Whole day"), required=False, initial=True)
    start_time = forms.TimeField(label=gettext_lazy("Start time"), required=False,
                                 widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    end_time = forms.TimeField(label=gettext_lazy("End time"), required=False,
                               widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    note = forms.CharField(label=gettext_lazy("Private note"), required=False, max_length=200,
                           help_text=gettext_lazy("Only staff see this."))

    def clean(self):
        data = super().clean()
        start_day = data.get("start_date")
        if not start_day:
            return data
        end_day = data.get("end_date") or start_day
        if end_day < start_day:
            self.add_error("end_date", _("The end date must be on or after the start date."))
            return data
        if data.get("all_day"):
            data["start"] = day_bounds(start_day)[0]
            data["end"] = day_bounds(end_day)[1]
        else:
            if not data.get("start_time") or not data.get("end_time"):
                raise forms.ValidationError(_("Enter a start and end time, or tick Whole day."))
            tz = timezone.get_default_timezone()
            data["start"] = timezone.make_aware(datetime.combine(start_day, data["start_time"]),
                                                tz)
            data["end"] = timezone.make_aware(datetime.combine(end_day, data["end_time"]), tz)
            if data["end"] <= data["start"]:
                self.add_error("end_time", _("The end must be after the start."))
        return data


def _month_param(value: str | None, today: date) -> date:
    try:
        year, month = (int(part) for part in (value or "").split("-"))
        return date(year, month, 1)
    except ValueError:
        return today.replace(day=1)


@staff_required
def calendar_view(request):
    today = timezone.localdate()
    month = _month_param(request.GET.get("month"), today)
    artist = Artist.default()
    form = BlockForm(initial={"start_date": request.GET.get("date") or today, "all_day": True})
    if request.method == "POST":
        form = BlockForm(request.POST)
        if form.is_valid() and artist:
            try:
                add_block(artist=artist, start=form.cleaned_data["start"],
                          end=form.cleaned_data["end"], note=form.cleaned_data.get("note", ""),
                          staff=request.user, http_request=request)
            except BookingConflict as exc:
                form.add_error(None, _("This overlaps something already on the calendar."))
                form.conflicts = exc.conflicts
            else:
                messages.success(request, _("Calendar block added."))
                start = timezone.localtime(form.cleaned_data["start"]).date()
                return redirect(f"{request.path}?month={start:%Y-%m}")

    weeks = pycalendar.Calendar(firstweekday=pycalendar.SATURDAY).monthdatescalendar(
        month.year, month.month)
    grid_start, grid_end = weeks[0][0], weeks[-1][-1] + timedelta(days=1)
    window = (day_bounds(grid_start)[0], day_bounds(grid_end)[0])
    reservations = list(
        Reservation.objects.filter(is_active=True, during__overlap=window)
        .select_related("artist", "appointment__enquiry__request__customer",
                        "appointment__quote").order_by("during"))
    by_day = defaultdict(list)
    for item in reservations:
        start = timezone.localtime(item.during.lower).date()
        end = timezone.localtime(item.during.upper - timedelta(microseconds=1)).date()
        d = max(start, grid_start)
        while d <= min(end, grid_end - timedelta(days=1)):
            by_day[d].append(item)
            d += timedelta(days=1)
    # Requests waiting for confirmation or an answer, by their quoted day
    pending = (WorkRequest.objects.filter(kind=RequestKind.BEAUTY,
                                          status__in=[RequestStatus.ACCEPTED,
                                                      RequestStatus.QUOTED])
               .select_related("customer").prefetch_related("quotes"))
    pending_by_day = defaultdict(list)
    for req in pending:
        live = next((q for q in req.quotes.all() if q.is_live), None)
        if live and live.starts_at:
            pending_by_day[timezone.localtime(live.starts_at).date()].append((req, live))

    grid = [[{"date": d, "in_month": d.month == month.month, "items": by_day.get(d, []),
              "pending": pending_by_day.get(d, []), "is_today": d == today} for d in week]
            for week in weeks]
    agenda = [day for week in grid for day in week
              if day["in_month"] and (day["items"] or day["pending"])]
    prev_month = (month - timedelta(days=1)).replace(day=1)
    next_month = (month + timedelta(days=32)).replace(day=1)
    upcoming = (Appointment.objects.filter(status=Appointment.Status.CONFIRMED,
                                           ends_at__gte=timezone.now())
                .select_related("enquiry__request__customer")[:8])
    return render(request, "dashboard/calendar.html", _ctx(
        slug="calendar", month=month, grid=grid, agenda=agenda, prev_month=prev_month,
        next_month=next_month, today=today, form=form, upcoming=upcoming,
        conflicts=getattr(form, "conflicts", []),
        month_blocks=[r for r in reservations if r.kind == Reservation.Kind.BLOCK
                      and r.during.upper > day_bounds(month)[0]
                      and r.during.lower < day_bounds(next_month)[0]],
        weekdays=[weeks[0][i] for i in range(7)]))


@staff_required
@require_POST
def remove_block_view(request, pk):
    block = get_object_or_404(Reservation, pk=pk, kind=Reservation.Kind.BLOCK)
    if remove_block(pk=pk, http_request=request):
        messages.success(request, _("Calendar block removed."))
    month = timezone.localtime(block.during.lower).strftime("%Y-%m")
    return redirect(f"{reverse('dashboard:calendar')}?month={month}")


# --- invoices --------------------------------------------------------------------------------

@staff_required
def invoice_list(request):
    invoices = invoices_visible_to(request.user).select_related("customer")[:200]
    return render(request, "dashboard/invoices.html", _ctx(slug="invoices", invoices=invoices))


@staff_required
def invoice_detail(request, reference, *, receipt_form=None, status=200):
    invoice = get_object_or_404(invoices_visible_to(request.user), reference=reference)
    context = _ctx(slug="invoices", invoice=invoice, lines=invoice.lines.all())
    if not invoice.is_ferry:
        context.update({
            "receipts": list(invoice.receipts.select_related("recorded_by")),
            "can_record": (invoice.status == Invoice.Status.ISSUED
                           and invoice.balance_due_paisa > 0),
            "receipt_form": receipt_form or ReceiptForm(initial={
                "received_on": timezone.localdate(),
                "amount_taka": invoice.balance_due_paisa // 100 or None}),
        })
    return render(request, "dashboard/invoice_detail.html", context, status=status)


@staff_required
@require_POST
def receipt_action(request, reference):
    """Record money received for a beauty booking, or void a mistaken record."""
    invoice = get_object_or_404(invoices_visible_to(request.user), reference=reference)
    if request.POST.get("action") == "void":
        reason = request.POST.get("reason", "").strip()
        if not reason:
            messages.error(request, _("Say why the record is wrong."))
        elif void_receipt(receipt_id=int(request.POST.get("receipt") or 0), staff=request.user,
                          reason=reason, http_request=request):
            messages.success(request, _("Record voided."))
        return redirect(invoice.get_staff_url() + "#receipts")
    form = ReceiptForm(request.POST)
    if form.is_valid():
        data = form.cleaned_data
        try:
            record_receipt(invoice_reference=invoice.reference, staff=request.user,
                           amount_paisa=form.amount_paisa, method=data["method"],
                           received_on=data["received_on"], reference=data["reference"],
                           note=data["note"], http_request=request)
        except PaymentError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, _("Payment recorded."))
            return redirect(invoice.get_staff_url() + "#receipts")
    return invoice_detail(request, reference, receipt_form=form, status=400)



def booking_context(work_request: WorkRequest) -> dict:
    """Quote and booking panel data for the staff request page."""
    if work_request.kind != RequestKind.BEAUTY:
        return {}
    from apps.beauty.booking import quote_conflicts

    quotes = list(work_request.quotes.prefetch_related("lines").select_related("acceptance"))
    live = next((q for q in quotes if q.is_live), None)
    enquiry = getattr(work_request, "beautyenquiry", None)
    if enquiry is None:
        return {}
    appointment = getattr(enquiry, "appointment", None)
    status = work_request.status
    return {
        "quotes": quotes,
        "live_quote": live,
        "appointment": appointment,
        "invoice": appointment.invoices.first() if appointment else None,
        "can_quote": status in QUOTABLE,
        "can_confirm": status == RequestStatus.ACCEPTED and live is not None,
        "confirm_conflicts": (quote_conflicts(live, enquiry.artist)
                              if status == RequestStatus.ACCEPTED and live else []),
        "can_complete": (appointment is not None
                         and appointment.status == Appointment.Status.CONFIRMED
                         and appointment.starts_at <= timezone.now()),
        "can_cancel_booking": (appointment is not None
                               and appointment.status == Appointment.Status.CONFIRMED),
        "cancel_form": CancelBookingForm(),
    }
