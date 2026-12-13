from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Role, User
from apps.billing.forms import MAX_TAKA, _date_input
from apps.core.money import PAISA_PER_TAKA

from .models import DiscountCode
from .services import CODE_RE, normalise


def _taka(label, help_text="", required=False):
    return forms.IntegerField(label=label, required=required, min_value=0, max_value=MAX_TAKA,
                              help_text=help_text,
                              widget=forms.NumberInput(attrs={"inputmode": "numeric",
                                                              "class": "w-36"}))


class DiscountCodeForm(forms.ModelForm):
    amount_taka = _taka(_("Amount off (৳)"))
    max_discount_taka = _taka(_("Most a single order can save (৳)"),
                              _("Optional, for percentage codes."))
    min_items_taka = _taka(_("Minimum item total (৳)"), _("Optional. Delivery doesn't count."))
    customer_emails = forms.CharField(
        label=_("Customers who can use it"), required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text=_("Only for “Only the customers listed”: their account emails, separated by "
                    "commas or new lines."))

    class Meta:
        model = DiscountCode
        fields = ["code", "description", "kind", "percent", "eligibility", "starts_on",
                  "ends_on", "max_redemptions", "max_per_customer", "is_active"]
        labels = {
            "code": _("Code"), "description": _("Private note"), "kind": _("Type"),
            "percent": _("Percent off"), "eligibility": _("Who can use it"),
            "starts_on": _("Valid from"), "ends_on": _("Valid until (inclusive)"),
            "max_redemptions": _("Total uses allowed"),
            "max_per_customer": _("Uses per customer"), "is_active": _("Active"),
        }
        help_texts = {
            "code": _("3–20 letters, digits or dashes, e.g. EID10. Customers can type it in "
                      "any case."),
            "description": _("Only staff see this."),
            "max_redemptions": _("Leave empty for no limit. Cancelled orders give their use "
                                 "back."),
        }
        widgets = {"starts_on": _date_input(), "ends_on": _date_input(),
                   "kind": forms.RadioSelect, "eligibility": forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["percent"].widget.attrs.update({"min": 1, "max": 90, "class": "w-24"})
        self.fields["max_redemptions"].widget.attrs["class"] = "w-28"
        self.fields["max_per_customer"].widget.attrs["class"] = "w-24"
        code = self.instance
        if code.pk:
            for field, source in (("amount_taka", "amount_paisa"),
                                  ("max_discount_taka", "max_discount_paisa"),
                                  ("min_items_taka", "min_items_paisa")):
                value = getattr(code, source)
                self.initial[field] = value // PAISA_PER_TAKA if value else None
            self.initial["customer_emails"] = "\n".join(
                code.customers.order_by("email").values_list("email", flat=True))

    def clean_code(self):
        value = normalise(self.cleaned_data["code"])
        if not CODE_RE.match(value):
            raise forms.ValidationError(_("Use 3–20 letters, digits or dashes."))
        clash = DiscountCode.objects.filter(code=value).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError(_("There's already a code with this name."))
        return value

    def clean_customer_emails(self):
        raw = self.cleaned_data.get("customer_emails") or ""
        emails = sorted({e.strip().lower() for e in raw.replace(",", "\n").split() if e.strip()})
        users = list(User.objects.filter(email__in=emails, role=Role.CUSTOMER))
        missing = sorted(set(emails) - {u.email.lower() for u in users})
        if missing:
            raise forms.ValidationError(_("No customer account for: %(emails)s") % {
                "emails": ", ".join(missing)})
        return users

    def clean(self):
        data = super().clean()
        kind = data.get("kind")
        if kind == DiscountCode.Kind.PERCENT:
            percent = data.get("percent")
            if percent is None or not 1 <= percent <= 90:
                self.add_error("percent", _("Enter a percentage from 1 to 90."))
        elif kind == DiscountCode.Kind.AMOUNT and not data.get("amount_taka"):
            self.add_error("amount_taka", _("Enter the amount off."))
        start, end = data.get("starts_on"), data.get("ends_on")
        if start and end and end < start:
            self.add_error("ends_on", _("The end date is before the start date."))
        if (data.get("eligibility") == DiscountCode.Eligibility.LISTED
                and not data.get("customer_emails")):
            self.add_error("customer_emails", _("List at least one customer."))
        return data

    def save(self, commit=True):
        code = super().save(commit=False)
        data = self.cleaned_data
        if code.kind == DiscountCode.Kind.PERCENT:
            code.amount_paisa = None
            code.max_discount_paisa = ((data.get("max_discount_taka") or 0) * PAISA_PER_TAKA
                                       or None)
        else:
            code.percent = None
            code.max_discount_paisa = None
            code.amount_paisa = data["amount_taka"] * PAISA_PER_TAKA
        code.min_items_paisa = (data.get("min_items_taka") or 0) * PAISA_PER_TAKA
        if commit:
            code.save()
            listed = code.eligibility == DiscountCode.Eligibility.LISTED
            code.customers.set((data.get("customer_emails") or []) if listed else [])
        return code
