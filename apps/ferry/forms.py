"""Customer forms for Ferry: delivery details, checkout and asking for a quote."""

from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from phonenumber_field.formfields import PhoneNumberField

from apps.billing.models import PaymentMethod
from apps.core.forms import ClearErrorsMixin, TelInput
from apps.core.translation import translated
from apps.workflow.forms import MultiplePhotoField
from apps.workflow.photos import validate_uploads

MAX_MEASUREMENT = Decimal("300")


class DeliveryForm(ClearErrorsMixin, forms.Form):
    recipient_name = forms.CharField(label=_("Recipient's name"), max_length=150,
                                     widget=forms.TextInput(attrs={"autocomplete": "name"}))
    recipient_phone = PhoneNumberField(
        label=_("Recipient's phone"), region="BD",
        help_text=_("The courier calls this number. e.g. 01712 345678"),
        widget=TelInput())
    address = forms.CharField(
        label=_("Delivery address"), max_length=500,
        help_text=_("House, road, area and any landmark."),
        widget=forms.Textarea(attrs={"rows": 3, "autocomplete": "street-address"}))
    district = forms.CharField(label=_("District / city"), max_length=100,
                               widget=forms.TextInput(attrs={"autocomplete": "address-level2"}))
    delivery_notes = forms.CharField(label=_("Note for the delivery"), required=False,
                                     max_length=300, help_text=_("e.g. best time to call"))

    def clean_address(self):
        value = self.cleaned_data["address"].strip()
        if len(value) < 10:
            raise ValidationError(_("Please add the full address so the courier can find you."))
        return value


class CheckoutForm(DeliveryForm):
    payment_method = forms.ChoiceField(label=_("How would you like to pay?"),
                                       choices=PaymentMethod.choices, widget=forms.RadioSelect)
    discount_code = forms.CharField(
        label=_("Discount code"), required=False, max_length=30,
        widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "characters",
                                      "class": "w-48"}))
    accept_policies = forms.BooleanField(
        label=_("I have read the return, exchange and cancellation policy"), required=True,
        error_messages={"required": _("Please confirm you have read the policy.")})

    def __init__(self, *args, has_policies: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        if not has_policies:
            del self.fields["accept_policies"]


class QuoteRequestForm(ClearErrorsMixin, forms.Form):
    """Measurements for made-to-measure items, reference photos and notes."""

    submission_key = forms.UUIDField(widget=forms.HiddenInput)
    notes = forms.CharField(
        label=_("Anything Ferry should know?"), required=False, max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_("Colours, fabric, the occasion, when you need it by…"))
    photos = MultiplePhotoField(label=_("Reference photos"))

    def __init__(self, *args, priced, **kwargs):
        super().__init__(*args, **kwargs)
        self.priced = priced
        self.groups = []  # (priced line, [(field name, MeasurementField)])
        for p in priced.ok_lines:
            if not p.product.requires_measurements:
                continue
            rows = []
            for mf in p.product.measurement_fields.all():
                name = f"m_{p.line.pk}_{mf.pk}"
                unit = mf.get_unit_display()
                self.fields[name] = forms.DecimalField(
                    label=f"{translated(mf, 'label')} ({unit})", required=mf.is_required,
                    min_value=Decimal("1"), max_value=MAX_MEASUREMENT, decimal_places=1,
                    widget=forms.NumberInput(attrs={"inputmode": "decimal", "step": "0.5",
                                                    "class": "w-28"}))
                rows.append((name, mf))
            if rows:
                self.groups.append((p, rows))

    def measurement_groups(self):
        return [(p, [self[name] for name, _mf in rows]) for p, rows in self.groups]

    def clean(self):
        data = super().clean()
        data["measurements"] = {
            p.line.pk: [(mf, data[name]) for name, mf in rows if data.get(name)]
            for p, rows in self.groups
        }
        data["processed_photos"] = []
        try:
            data["processed_photos"] = validate_uploads(data.get("photos") or [])
        except ValidationError as exc:
            self.add_error("photos", exc)
        return data
