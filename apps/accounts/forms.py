from django import forms
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from phonenumber_field.formfields import PhoneNumberField

from apps.core.forms import ClearErrorsMixin, TelInput

from .models import CustomerProfile

# Autofill hints, so phones offer the saved name and number (and a number keypad).
NAME_INPUT = forms.TextInput(attrs={"autocomplete": "name"})
PHONE_INPUT = TelInput()


class SignupDetailsForm(ClearErrorsMixin, forms.Form):
    """Extra fields on allauth's signup form. Contact phone is required (verification later)."""

    full_name = forms.CharField(label=_("Full name"), max_length=150, widget=NAME_INPUT)
    phone = PhoneNumberField(
        label=_("Contact phone"), region="BD", widget=PHONE_INPUT,
        help_text=_("Bangladeshi mobile number, e.g. 01712 345678"))

    field_order = ["full_name", "email", "phone", "password1", "password2"]

    def signup(self, request, user):
        user.full_name = self.cleaned_data["full_name"]
        user.phone = self.cleaned_data["phone"]
        user.save(update_fields=["full_name", "phone", "is_staff", "email"])
        profile, _created = CustomerProfile.objects.get_or_create(user=user)
        lang = getattr(request, "LANGUAGE_CODE", "en")
        profile.preferred_language = "bn" if lang.startswith("bn") else "en"
        profile.save(update_fields=["preferred_language"])


class ProfileForm(ClearErrorsMixin, forms.Form):
    full_name = forms.CharField(label=_("Full name"), max_length=150, widget=NAME_INPUT)
    phone = PhoneNumberField(label=_("Contact phone"), region="BD", widget=PHONE_INPUT)
    preferred_language = forms.ChoiceField(
        label=_("Preferred language"), choices=CustomerProfile.Language.choices)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if len(settings.LANGUAGES) < 2:  # English-only site: nothing to choose
            del self.fields["preferred_language"]
