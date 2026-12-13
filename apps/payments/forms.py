from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.core.money import PAISA_PER_TAKA

from .models import BookingReceipt


def _taka(label, **kwargs):
    return forms.IntegerField(label=label, min_value=1, max_value=10_000_000,
                              widget=forms.NumberInput(attrs={"inputmode": "numeric"}), **kwargs)


class BkashSubmissionForm(forms.Form):
    """The customer tells us the transaction ID of a bKash payment. Never a PIN or code."""

    obligation = forms.IntegerField(widget=forms.HiddenInput)
    replaces = forms.IntegerField(widget=forms.HiddenInput, required=False)
    trx_id = forms.CharField(
        label=_("bKash transaction ID (TrxID)"), max_length=30,
        help_text=_("From the bKash confirmation message, e.g. 9BC4D7EF2A. Never share your PIN "
                    "or a verification code."),
        widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "characters",
                                      "spellcheck": "false", "class": "uppercase"}))
    amount = _taka(_("Amount sent (৳)"))
    sender_number = forms.CharField(
        label=_("bKash number you paid from"), required=False, max_length=20,
        help_text=_("Helps Ferry find your payment."),
        widget=forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "tel"}))

    def clean_amount(self):
        return self.cleaned_data["amount"] * PAISA_PER_TAKA


class VerifyForm(forms.Form):
    reason = forms.CharField(label=_("Reason (sent to the customer)"), required=False,
                             max_length=300)


class FulfilmentForm(forms.Form):
    step = forms.CharField(widget=forms.HiddenInput)
    carrier = forms.CharField(label=_("Courier"), required=False, max_length=80,
                              help_text=_("e.g. Pathao, Steadfast, RedX, Sundarban"))
    tracking_number = forms.CharField(label=_("Tracking number"), required=False, max_length=80)
    tracking_url = forms.URLField(label=_("Tracking link"), required=False,
                                  assume_scheme="https")


class CashForm(forms.Form):
    amount = _taka(_("Cash collected (৳)"))
    courier = forms.CharField(label=_("Courier"), required=False, max_length=80)
    note = forms.CharField(label=_("Note"), required=False, max_length=300)

    def clean_amount(self):
        return self.cleaned_data["amount"] * PAISA_PER_TAKA


class RefundForm(forms.Form):
    amount = _taka(_("Amount refunded (৳)"))
    method = forms.ChoiceField(label=_("Refunded by"),
                               choices=[("bkash", _("bKash")), ("cash", _("Cash"))])
    reference = forms.CharField(label=_("bKash transaction ID or note"), required=False,
                                max_length=40)
    note = forms.CharField(label=_("Note"), required=False, max_length=300)

    def clean_amount(self):
        return self.cleaned_data["amount"] * PAISA_PER_TAKA


class ReceiptForm(forms.Form):
    """Money received for a beauty booking."""

    amount_taka = forms.DecimalField(
        label=_("Amount received (৳)"), min_value=Decimal("1"), max_value=10_000_000,
        decimal_places=2, widget=forms.NumberInput(attrs={"inputmode": "decimal",
                                                          "step": "0.01", "class": "w-36"}))
    method = forms.ChoiceField(label=_("How"), choices=BookingReceipt.Method.choices)
    received_on = forms.DateField(label=_("Date received"),
                                  widget=forms.DateInput(attrs={"type": "date"},
                                                         format="%Y-%m-%d"))
    reference = forms.CharField(label=_("bKash transaction ID"), required=False, max_length=20,
                                help_text=_("If paid by bKash."))
    note = forms.CharField(label=_("Note"), required=False, max_length=300)

    def clean(self):
        data = super().clean()
        if data.get("method") == BookingReceipt.Method.BKASH and not data.get("reference"):
            self.add_error("reference", _("Enter the bKash transaction ID."))
        return data

    @property
    def amount_paisa(self) -> int:
        return int(self.cleaned_data["amount_taka"] * PAISA_PER_TAKA)
