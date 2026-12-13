from django import forms
from django.utils.translation import gettext_lazy as _

from apps.core.forms import ClearErrorsMixin

RATING_CHOICES = [(n, n) for n in range(5, 0, -1)]


class ReviewForm(ClearErrorsMixin, forms.Form):
    rating = forms.TypedChoiceField(label=_("Your rating"), choices=RATING_CHOICES, coerce=int,
                                    widget=forms.RadioSelect,
                                    error_messages={"required": _("Please choose a rating.")})
    body = forms.CharField(
        label=_("Your review"), min_length=10, max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_("What went well, and what could be better? Mimy reads every review before "
                    "it is published. Please don't include phone numbers or addresses."))


class ModerateForm(forms.Form):
    reply = forms.CharField(label=_("Public reply"), required=False, max_length=600,
                            widget=forms.Textarea(attrs={"rows": 2}))
    note = forms.CharField(label=_("Private note"), required=False, max_length=300)
