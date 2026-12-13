from decimal import Decimal

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.billing.forms import MAX_TAKA, _date_input
from apps.core.models import Business
from apps.core.money import PAISA_PER_TAKA
from apps.core.translation import translated
from apps.workflow.models import WorkRequest

from .models import Expense


class ExpenseForm(forms.ModelForm):
    amount_taka = forms.DecimalField(
        label=_("Amount (৳)"), min_value=Decimal("0.01"), max_value=MAX_TAKA, decimal_places=2,
        widget=forms.NumberInput(attrs={"inputmode": "decimal", "step": "0.01",
                                        "class": "w-36"}))
    reference = forms.CharField(
        label=_("Booking or order"), required=False, max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "MT-2026-00001", "class": "w-44"}),
        help_text=_("Its reference, if the expense was for one booking or order."))

    class Meta:
        model = Expense
        fields = ["business", "spent_on", "category", "description", "paid_to", "method"]
        labels = {"business": _("Business"), "spent_on": _("Date"), "category": _("Category"),
                  "description": _("What was it for?"), "paid_to": _("Paid to"),
                  "method": _("Paid by")}
        widgets = {"spent_on": _date_input()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["business"].queryset = Business.objects.order_by("pk")
        self.fields["business"].empty_label = None
        self.fields["business"].label_from_instance = lambda b: translated(b, "name")
        if self.instance.pk:
            self.initial["amount_taka"] = self.instance.amount_paisa / PAISA_PER_TAKA
            if self.instance.request_id:
                self.initial["reference"] = self.instance.request.reference
        else:
            self.initial.setdefault("spent_on", timezone.localdate())

    def clean_spent_on(self):
        value = self.cleaned_data["spent_on"]
        if value > timezone.localdate():
            raise forms.ValidationError(_("The date can't be in the future."))
        return value

    def clean(self):
        data = super().clean()
        reference = (data.get("reference") or "").strip().upper()
        data["request"] = None
        if reference:
            request = WorkRequest.objects.filter(reference=reference).first()
            if request is None:
                self.add_error("reference", _("No booking or order with this reference."))
            elif data.get("business") and request.business_id != data["business"].pk:
                self.add_error("reference", _("This reference belongs to the other business."))
            else:
                data["request"] = request
        return data

    def save(self, commit=True):
        expense = super().save(commit=False)
        expense.amount_paisa = int(self.cleaned_data["amount_taka"] * PAISA_PER_TAKA)
        expense.request = self.cleaned_data.get("request")
        if commit:
            expense.save()
        return expense
