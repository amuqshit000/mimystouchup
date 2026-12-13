"""Shared form helpers."""

from django import forms
from django.utils.translation import gettext_lazy as _


class TelInput(forms.TextInput):
    """A phone field: type="tel" with autofill and the phone keypad."""

    input_type = "tel"

    def __init__(self, attrs=None):
        super().__init__({"autocomplete": "tel", "inputmode": "tel", **(attrs or {})})


class ClearErrorsMixin:
    """Replace Django's generic "This field is required." with a message that says what to do.

    The error summary already shows the field's label ("Delivery address: …"), so the message
    itself only needs the next step. Fields that set their own "required" message keep it.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        default = forms.Field.default_error_messages["required"]
        for field in self.fields.values():
            if field.error_messages.get("required") != default:
                continue
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                message = _("Please tick this box to continue.")
            elif isinstance(widget, (forms.RadioSelect, forms.Select,
                                     forms.CheckboxSelectMultiple)):
                message = _("Please choose one.")
            elif isinstance(field, forms.DateField):
                message = _("Please pick a date.")
            elif isinstance(field, forms.TimeField):
                message = _("Please pick a time.")
            elif isinstance(field, (forms.FileField, forms.ImageField)):
                message = _("Please add a file.")
            else:
                message = _("Please fill this in.")
            field.error_messages["required"] = message
