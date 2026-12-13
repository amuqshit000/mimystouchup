"""Staff quote form for beauty enquiries. Prices are entered in whole taka and stored in paisa."""

import uuid
from datetime import datetime, time, timedelta

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.beauty.booking import conflicts_for, day_bounds
from apps.beauty.models import Artist, BeautyEnquiry
from apps.core.money import PAISA_PER_TAKA

from .models import LineKind, PaymentMethod
from .quotes import LineInput, QuoteInput

MAX_TAKA = 10_000_000
EXTRA_LINES = 3


def _date_input():
    # Browsers need ISO dates in date inputs, whatever the page language.
    return forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


def _taka_field(label, required=False, initial=None, help_text=""):
    return forms.IntegerField(label=label, required=required, min_value=0, max_value=MAX_TAKA,
                              initial=initial, help_text=help_text,
                              widget=forms.NumberInput(attrs={"inputmode": "numeric",
                                                              "step": "1"}))


def _taka(paisa: int) -> int:
    return paisa // PAISA_PER_TAKA


class BeautyQuoteForm(forms.Form):
    submission_key = forms.UUIDField(widget=forms.HiddenInput)
    service_date = forms.DateField(label=_("Date"), widget=_date_input())
    start_time = forms.TimeField(label=_("Start time"),
                                 widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    end_time = forms.TimeField(label=_("Finish time"),
                               widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    travel_before = forms.IntegerField(
        label=_("Travel time before (minutes)"), min_value=0, max_value=480, initial=0,
        help_text=_("Blocked on your calendar before the start. Not shown to the customer."))
    travel_after = forms.IntegerField(
        label=_("Travel time after (minutes)"), min_value=0, max_value=480, initial=0,
        help_text=_("Blocked on your calendar after the finish."))
    travel_fee = _taka_field(_("Travel charge (৳)"))
    discount = _taka_field(_("Discount (৳)"), initial=0)
    valid_until = forms.DateField(
        label=_("Quote valid until"), widget=_date_input(),
        help_text=_("The customer can accept until the end of this day."))
    note = forms.CharField(
        label=_("Message to the customer"), required=False, max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, enquiry: BeautyEnquiry, today=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.enquiry = enquiry
        self.today = today or timezone.localdate()
        self.is_travel = enquiry.location == BeautyEnquiry.Location.TRAVEL
        self.lines = list(enquiry.lines.select_related("service"))
        for line in self.lines:
            self.fields[f"qty_{line.pk}"] = forms.IntegerField(
                label=_("People"), min_value=0, max_value=50, initial=line.client_count,
                widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
            self.fields[f"price_{line.pk}"] = _taka_field(
                _("Price each (৳)"), required=True, initial=_taka(line.starting_price_paisa))
        for n in range(1, EXTRA_LINES + 1):
            self.fields[f"extra_desc_{n}"] = forms.CharField(
                label=_("Description"), required=False, max_length=200)
            self.fields[f"extra_qty_{n}"] = forms.IntegerField(
                label=_("Quantity"), required=False, min_value=1, max_value=50, initial=1,
                widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
            self.fields[f"extra_price_{n}"] = _taka_field(_("Price each (৳)"))
        if self.is_travel:
            self.fields["travel_fee"].required = True
            self.fields["travel_fee"].help_text = _(
                "Worked out for this venue. Enter 0 if there is no charge.")
        else:
            del self.fields["travel_fee"]

        if not self.is_bound:
            self.initial.setdefault("submission_key", uuid.uuid4())
            self.initial.setdefault("service_date", enquiry.event_date)
            self.initial.setdefault("start_time", enquiry.preferred_start)
            minutes = sum(line.service.typical_duration_minutes * line.client_count
                          for line in self.lines) or 60
            start = datetime.combine(enquiry.event_date, enquiry.preferred_start)
            latest = datetime.combine(enquiry.event_date, time(23, 30))
            end = min(start + timedelta(minutes=minutes), latest)
            self.initial.setdefault("end_time", end.time() if end > start else time(23, 59))
            travel_minutes = 60 if self.is_travel else 0
            self.initial.setdefault("travel_before", travel_minutes)
            self.initial.setdefault("travel_after", travel_minutes)
            self.initial.setdefault("valid_until", max(
                self.today, min(self.today + timedelta(days=7),
                                enquiry.event_date - timedelta(days=1))))

    # Layout helpers for the template
    def service_rows(self):
        return [(line, self[f"qty_{line.pk}"], self[f"price_{line.pk}"]) for line in self.lines]

    def extra_rows(self):
        return [(self[f"extra_desc_{n}"], self[f"extra_qty_{n}"], self[f"extra_price_{n}"])
                for n in range(1, EXTRA_LINES + 1)]

    def _aware(self, day, at):
        return timezone.make_aware(datetime.combine(day, at), timezone.get_default_timezone())

    def clean(self):
        data = super().clean()
        lines: list[LineInput] = []
        for line in self.lines:
            qty, price = data.get(f"qty_{line.pk}"), data.get(f"price_{line.pk}")
            if qty and price is not None:
                lines.append(LineInput(
                    kind=LineKind.SERVICE, service=line.service,
                    description_en=line.service_name_en, description_bn=line.service_name_bn,
                    quantity=qty, unit_price_paisa=price * PAISA_PER_TAKA))
        if self.is_travel and data.get("travel_fee"):
            lines.append(LineInput(kind=LineKind.TRAVEL, description_en="Travel",
                                   description_bn="যাতায়াত", quantity=1,
                                   unit_price_paisa=data["travel_fee"] * PAISA_PER_TAKA))
        for n in range(1, EXTRA_LINES + 1):
            desc = (data.get(f"extra_desc_{n}") or "").strip()
            price = data.get(f"extra_price_{n}")
            if not desc and price in (None, 0):
                continue
            if not desc:
                self.add_error(f"extra_desc_{n}", _("Describe this charge."))
                continue
            if price is None:
                self.add_error(f"extra_price_{n}", _("Enter a price for this line."))
                continue
            lines.append(LineInput(kind=LineKind.OTHER, description_en=desc,
                                   quantity=data.get(f"extra_qty_{n}") or 1,
                                   unit_price_paisa=price * PAISA_PER_TAKA))
        if not any(line.kind == LineKind.SERVICE for line in lines):
            raise forms.ValidationError(_("Include at least one service with one or more "
                                          "people."))
        subtotal = sum(line.amount_paisa for line in lines)
        discount = (data.get("discount") or 0) * PAISA_PER_TAKA
        if discount > subtotal:
            self.add_error("discount", _("The discount can't be more than the subtotal."))

        day, start_t, end_t = (data.get("service_date"), data.get("start_time"),
                               data.get("end_time"))
        starts_at = ends_at = None
        if day and start_t and end_t:
            starts_at, ends_at = self._aware(day, start_t), self._aware(day, end_t)
            if ends_at <= starts_at:
                self.add_error("end_time", _("The finish time must be after the start time."))
            elif starts_at <= timezone.now():
                self.add_error("start_time", _("The start time must be in the future."))
        valid_until = data.get("valid_until")
        deadline = None
        if valid_until:
            if valid_until < self.today:
                self.add_error("valid_until", _("Choose today or a later date."))
            elif day and valid_until > day:
                self.add_error("valid_until", _("The quote must expire on or before the "
                                                "appointment date."))
            else:
                # 23:59 on the chosen day, so it reads as that day everywhere it's shown.
                deadline = day_bounds(valid_until)[1] - timedelta(minutes=1)
                if starts_at:
                    deadline = min(deadline, starts_at)

        self.conflicts = []
        if not self.errors and starts_at and ends_at:
            artist = self.enquiry.artist or Artist.default()
            before = timedelta(minutes=data.get("travel_before") or 0)
            after = timedelta(minutes=data.get("travel_after") or 0)
            self.conflicts = conflicts_for(artist, starts_at - before, ends_at + after)
            if self.conflicts:
                raise forms.ValidationError(_(
                    "This time, including travel, overlaps a booking or block on your "
                    "calendar. Choose another time or remove the block first."))

        if not self.errors:
            self.quote_input = QuoteInput(
                lines=lines, valid_until=deadline, submission_key=data["submission_key"],
                discount_paisa=discount, starts_at=starts_at, ends_at=ends_at,
                travel_before_minutes=data.get("travel_before") or 0,
                travel_after_minutes=data.get("travel_after") or 0,
                note=data.get("note", ""))
        return data


# --- Ferry -------------------------------------------------------------------------------------

def ferry_quote_source(work_request) -> dict:
    """Starting point for a Ferry quote: the previous revision, else the placed order, else the
    requested items. Returns {"items": [...], "extras": [...], ...initial values}."""
    from apps.ferry.models import FerryOrder

    from .quotes import latest_quote

    business = work_request.business
    previous = latest_quote(work_request)
    order = FerryOrder.objects.filter(pk=work_request.pk).first()
    detail = work_request.ferryrequest
    source = {"items": [], "extras": [], "delivery": detail.delivery_fee_paisa, "discount": 0,
              "payment_method": PaymentMethod.COD,
              "advance_percent": business.cod_advance_percent, "lead_time": ""}
    if previous is not None:
        for line in previous.lines.all():
            row = {"description_en": line.description_en, "description_bn": line.description_bn,
                   "quantity": line.quantity, "unit_price_paisa": line.unit_price_paisa}
            if line.kind == LineKind.GARMENT:
                source["items"].append(row)
            elif line.kind == LineKind.OTHER:
                source["extras"].append(row)
        source.update(
            delivery=sum(line.amount_paisa for line in previous.lines.all()
                         if line.kind == LineKind.DELIVERY),
            discount=previous.discount_paisa,
            payment_method=previous.payment_method or PaymentMethod.COD,
            advance_percent=previous.advance_percent or 100, lead_time=previous.lead_time)
    elif order is not None:
        for line in order.lines.all():
            options_en = f" ({line.options_en})" if line.options_en else ""
            options_bn = f" ({line.options_bn})" if line.options_bn else ""
            row = {"description_en": line.description_en + options_en,
                   "description_bn": line.description_bn + options_bn,
                   "quantity": line.quantity, "unit_price_paisa": line.unit_price_paisa}
            source["items" if line.kind == "garment" else "extras"].append(row)
        source.update(delivery=order.delivery_fee_paisa, discount=order.discount_paisa,
                      payment_method=order.payment_method,
                      advance_percent=order.advance_percent or 100, lead_time=order.lead_time)
    else:
        for line in detail.lines.all():
            options_en = f" ({line.options_en})" if line.options_en else ""
            options_bn = f" ({line.options_bn})" if line.options_bn else ""
            source["items"].append({
                "description_en": line.product_name_en + options_en,
                "description_bn": (line.product_name_bn or line.product_name_en) + options_bn,
                "quantity": line.quantity, "unit_price_paisa": line.unit_price_paisa})
    return source


class FerryQuoteForm(forms.Form):
    """Staff quote for a Ferry request, or a proposed change to a placed order."""

    submission_key = forms.UUIDField(widget=forms.HiddenInput)
    delivery_fee = _taka_field(_("Delivery charge (৳)"), required=True,
                               help_text=_("The area's usual fee is filled in. Change it for "
                                           "volume or distance; 0 for free delivery."))
    discount = _taka_field(_("Discount (৳)"), initial=0)
    lead_time = forms.CharField(
        label=_("Ready in"), required=False, max_length=120,
        help_text=_("e.g. 10–12 days after the advance is received. Written in the customer's "
                    "language."))
    payment_method = forms.ChoiceField(label=_("Payment"), choices=PaymentMethod.choices,
                                       widget=forms.RadioSelect)
    advance_percent = forms.IntegerField(
        label=_("Advance (%)"), min_value=1, max_value=100,
        widget=forms.NumberInput(attrs={"inputmode": "numeric", "class": "w-24"}),
        help_text=_("Cash on delivery: 25–50% of the item price, plus delivery, upfront. "
                    "bKash: 100 means paid in full before you start; less means an advance now "
                    "and the rest before dispatch."))
    valid_until = forms.DateField(
        label=_("Quote valid until"), widget=_date_input(),
        help_text=_("The customer can accept until the end of this day."))
    note = forms.CharField(
        label=_("Confirmed details and message to the customer"), required=False,
        max_length=2000, widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_("Fabric, colour, measurements you confirmed, anything agreed in the chat."))

    def __init__(self, *args, source: dict, today=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.today = today or timezone.localdate()
        self.items = source["items"]
        for n, row in enumerate(self.items):
            self.fields[f"item_qty_{n}"] = forms.IntegerField(
                label=_("Quantity"), min_value=0, max_value=50, initial=row["quantity"],
                widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
            self.fields[f"item_price_{n}"] = _taka_field(
                _("Price each (৳)"), required=True, initial=_taka(row["unit_price_paisa"]))
        for n in range(1, EXTRA_LINES + 1):
            self.fields[f"extra_desc_{n}"] = forms.CharField(
                label=_("Description"), required=False, max_length=200)
            self.fields[f"extra_qty_{n}"] = forms.IntegerField(
                label=_("Quantity"), required=False, min_value=1, max_value=50, initial=1,
                widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
            self.fields[f"extra_price_{n}"] = _taka_field(_("Price each (৳)"))
        if not self.is_bound:
            self.initial.setdefault("submission_key", uuid.uuid4())
            self.initial.setdefault("delivery_fee", _taka(source["delivery"]))
            self.initial.setdefault("discount", _taka(source["discount"]))
            self.initial.setdefault("payment_method", source["payment_method"])
            self.initial.setdefault("advance_percent", source["advance_percent"])
            self.initial.setdefault("lead_time", source["lead_time"])
            self.initial.setdefault("valid_until", self.today + timedelta(days=7))
            for n, row in enumerate(source["extras"][:EXTRA_LINES], start=1):
                self.initial.update({f"extra_desc_{n}": row["description_en"],
                                     f"extra_qty_{n}": row["quantity"],
                                     f"extra_price_{n}": _taka(row["unit_price_paisa"])})

    def item_rows(self):
        return [(row, self[f"item_qty_{n}"], self[f"item_price_{n}"])
                for n, row in enumerate(self.items)]

    def extra_rows(self):
        return [(self[f"extra_desc_{n}"], self[f"extra_qty_{n}"], self[f"extra_price_{n}"])
                for n in range(1, EXTRA_LINES + 1)]

    def clean(self):
        from apps.billing.models import COD_ADVANCE_RANGE

        data = super().clean()
        lines: list[LineInput] = []
        for n, row in enumerate(self.items):
            qty, price = data.get(f"item_qty_{n}"), data.get(f"item_price_{n}")
            if qty and price is not None:
                lines.append(LineInput(kind=LineKind.GARMENT,
                                       description_en=row["description_en"],
                                       description_bn=row["description_bn"], quantity=qty,
                                       unit_price_paisa=price * PAISA_PER_TAKA))
        for n in range(1, EXTRA_LINES + 1):
            desc = (data.get(f"extra_desc_{n}") or "").strip()
            price = data.get(f"extra_price_{n}")
            if not desc and price in (None, 0):
                continue
            if not desc:
                self.add_error(f"extra_desc_{n}", _("Describe this charge."))
                continue
            if price is None:
                self.add_error(f"extra_price_{n}", _("Enter a price for this line."))
                continue
            lines.append(LineInput(kind=LineKind.OTHER, description_en=desc, description_bn=desc,
                                   quantity=data.get(f"extra_qty_{n}") or 1,
                                   unit_price_paisa=price * PAISA_PER_TAKA))
        if not lines:
            raise forms.ValidationError(_("Include at least one item."))
        items = sum(line.amount_paisa for line in lines)
        discount = (data.get("discount") or 0) * PAISA_PER_TAKA
        if discount > items:
            self.add_error("discount", _("The discount can't be more than the item price."))
        delivery = (data.get("delivery_fee") or 0) * PAISA_PER_TAKA
        if delivery:
            lines.append(LineInput(kind=LineKind.DELIVERY, description_en="Delivery",
                                   description_bn="ডেলিভারি", quantity=1,
                                   unit_price_paisa=delivery))
        method, percent = data.get("payment_method"), data.get("advance_percent")
        low, high = COD_ADVANCE_RANGE
        if method == PaymentMethod.COD and percent is not None and not low <= percent <= high:
            self.add_error("advance_percent", _(
                "For cash on delivery the advance must be between %(low)s%% and %(high)s%%.")
                % {"low": low, "high": high})
        valid_until = data.get("valid_until")
        deadline = None
        if valid_until:
            if valid_until < self.today:
                self.add_error("valid_until", _("Choose today or a later date."))
            elif valid_until > self.today + timedelta(days=60):
                self.add_error("valid_until", _("Choose a date within 60 days."))
            else:
                deadline = day_bounds(valid_until)[1] - timedelta(minutes=1)
        if not self.errors:
            self.quote_input = QuoteInput(
                lines=lines, valid_until=deadline, submission_key=data["submission_key"],
                discount_paisa=discount, note=data.get("note", ""), payment_method=method,
                advance_percent=None if method == PaymentMethod.BKASH and percent == 100
                else percent, lead_time=data.get("lead_time", ""))
        return data
