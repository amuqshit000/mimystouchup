from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from phonenumber_field.formfields import PhoneNumberField

from apps.core.forms import ClearErrorsMixin, TelInput
from apps.workflow.forms import MultiplePhotoField
from apps.workflow.photos import validate_uploads

from . import availability
from .models import Artist, BeautyEnquiry, ServiceCategory, TravelArea

MAX_CLIENTS_PER_SERVICE = 50


def _date_input():
    return forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


def _time_input():
    return forms.TimeInput(attrs={"type": "time", "step": 900}, format="%H:%M")


class EnquiryForm(ClearErrorsMixin, forms.Form):
    submission_key = forms.UUIDField(widget=forms.HiddenInput)
    event_date = forms.DateField(label=_("Event date"), widget=_date_input())
    preferred_start = forms.TimeField(
        label=_("Preferred start time"), widget=_time_input(),
        help_text=_("When you'd like Mimy to begin."))
    ready_by = forms.TimeField(
        label=_("Ready by"), required=False, widget=_time_input(),
        help_text=_("Optional: when you need to be completely ready."))
    alternate_date = forms.DateField(label=_("Alternate date"), required=False,
                                     widget=_date_input())
    alternate_start = forms.TimeField(label=_("Alternate start time"), required=False,
                                      widget=_time_input())
    location = forms.ChoiceField(label=_("Where should Mimy work?"),
                                 choices=BeautyEnquiry.Location.choices,
                                 widget=forms.RadioSelect, initial=BeautyEnquiry.Location.STUDIO)
    travel_area = forms.ModelChoiceField(label=_("Area"), required=False,
                                         queryset=TravelArea.objects.none(),
                                         empty_label=_("Choose an area"))
    venue_name = forms.CharField(label=_("Venue name"), required=False, max_length=150)
    venue_address = forms.CharField(label=_("Venue address"), required=False, max_length=500,
                                    widget=forms.Textarea(attrs={"rows": 2}))
    venue_notes = forms.CharField(label=_("Directions or venue notes"), required=False,
                                  max_length=300)
    contact_phone = PhoneNumberField(
        label=_("Contact phone for the day"), region="BD",
        widget=TelInput())
    notes = forms.CharField(
        label=_("Anything else Mimy should know?"), required=False, max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_("Outfit colours, skin concerns, the look you have in mind…"))
    photos = MultiplePhotoField(label=_("Inspiration photos"))

    def __init__(self, *args, services, today=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.services = list(services)
        self.today = today or timezone.localdate()
        self.fields["travel_area"].queryset = TravelArea.objects.filter(is_active=True)
        tomorrow = self.today + timedelta(days=1)
        horizon = self.today + timedelta(days=availability.HORIZON_DAYS)
        for name in ("event_date", "alternate_date"):
            self.fields[name].widget.attrs.update(min=tomorrow.isoformat(),
                                                  max=horizon.isoformat())
        for service in self.services:
            self.fields[f"service_{service.pk}"] = forms.IntegerField(
                label=service.t("name"), required=False, min_value=0,
                max_value=MAX_CLIENTS_PER_SERVICE, initial=0,
                widget=forms.NumberInput(attrs={"inputmode": "numeric", "class": "w-20"}))

    # -- layout helpers for the template ----------------------------------------------------
    def service_groups(self):
        groups = []
        for value, label in ServiceCategory.choices:
            rows = [(s, self[f"service_{s.pk}"]) for s in self.services if s.category == value]
            if rows:
                groups.append((label, rows))
        return groups

    # -- validation -------------------------------------------------------------------------
    def _check_date(self, field, value):
        if not value:
            return
        status = availability.day_statuses(Artist.default(), value,
                                           value + timedelta(days=1), self.today).get(value)
        if value <= self.today:
            self.add_error(field, _("Please choose a date from tomorrow onwards."))
        elif status == availability.PAST:
            self.add_error(field, _("Bookings open up to a year ahead. Please choose an "
                                    "earlier date."))
        elif status == availability.UNAVAILABLE:
            self.add_error(field, _("Mimy isn't available on this date. Please choose "
                                    "another day."))

    def clean(self):
        data = super().clean()
        lines = []
        for service in self.services:
            count = data.get(f"service_{service.pk}") or 0
            if count:
                lines.append((service, count))
        if not lines:
            raise ValidationError(_("Choose at least one service and how many people need it."),
                                  code="no_services")
        data["lines"] = lines

        self._check_date("event_date", data.get("event_date"))
        self._check_date("alternate_date", data.get("alternate_date"))
        start, ready = data.get("preferred_start"), data.get("ready_by")
        if start and ready and ready <= start:
            self.add_error("ready_by", _("The ready-by time should be after the start time."))
        if data.get("alternate_start") and not data.get("alternate_date"):
            self.add_error("alternate_date", _("Add the alternate date for this time."))

        if data.get("location") == BeautyEnquiry.Location.TRAVEL:
            if not data.get("travel_area"):
                self.add_error("travel_area", _("Choose the area where your venue is."))
            if not (data.get("venue_address") or "").strip():
                self.add_error("venue_address", _("Add the venue address so Mimy can plan "
                                                  "travel."))
            studio_only = [s.t("name") for s, _count in lines if not s.offers_travel]
            if studio_only:
                self.add_error("location", _("These services are only available in the studio: "
                                             "%(names)s") % {"names": ", ".join(studio_only)})
        else:
            data["travel_area"] = None

        data["processed_photos"] = []
        try:
            data["processed_photos"] = validate_uploads(data.get("photos") or [])
        except ValidationError as exc:
            self.add_error("photos", exc)
        return data
