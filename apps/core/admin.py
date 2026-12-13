from django import forms
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .admin_site import StaffContentAdmin
from .models import Business


class BusinessForm(forms.ModelForm):
    class Meta:
        model = Business
        fields = "__all__"  # noqa: DJ007 (the admin fieldsets choose what is shown)

    def clean_ai_replies_enabled(self):
        """Automatic replies reach customers only after the current model passed the
        bilingual evaluation."""
        from apps.assistant.evaluation import latest_passing_run
        from apps.integrations import chat_reply_adapter

        value = self.cleaned_data.get("ai_replies_enabled")
        if value and not (self.instance and self.instance.ai_replies_enabled):
            if not chat_reply_adapter().enabled:
                raise forms.ValidationError(_("No local model is set up yet."))
            if latest_passing_run() is None:
                raise forms.ValidationError(_(
                    "Run the evaluation first (Dashboard → Assistant). Automatic replies can be "
                    "switched on once the current model passes it."))
        return value


@admin.register(Business)
class BusinessAdmin(StaffContentAdmin):
    """Brand content and contact details: the business manager and the owner edit these.
    The two brands are fixed, so they can't be added or deleted here."""

    form = BusinessForm
    list_display = ("name_en", "slug", "contact_phone", "is_active", "ai_replies_enabled")
    readonly_fields = ("slug",)
    fieldsets = [
        (None, {"fields": ("slug", "name_en", "name_bn", "tagline_en", "tagline_bn",
                           "is_active")}),
        (_("Logo and portrait"), {"fields": ("logo", "portrait", "portrait_alt_en",
                                             "portrait_alt_bn")}),
        (_("About page"), {"fields": ("about_en", "about_bn")}),
        (_("Contact"), {"fields": ("contact_email", "contact_phone", "whatsapp_number",
                                   "messenger_url", "facebook_url", "instagram_url")}),
        (_("Studio"), {"fields": ("address_en", "address_bn", "maps_url", "opening_hours_en",
                                  "opening_hours_bn")}),
        (_("Search engines and link previews"), {"fields": ("meta_description_en",
                                                            "meta_description_bn")}),
        (_("Ferry shop"), {"fields": ("checkout_enabled", "cod_advance_percent", "policies_en",
                                      "policies_bn"),
                           "description": _("Only used for Ferry.")}),
        (_("Automatic chat replies"), {"fields": ("ai_replies_enabled",)}),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
