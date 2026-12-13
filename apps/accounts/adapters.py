from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request):
        return getattr(settings, "ACCOUNT_ALLOW_SIGNUP", True)

    def save_user(self, request, user, form, commit=True):
        # Public sign-up always creates customers; staff roles are granted by the owner only.
        from .models import Role

        user.role = Role.CUSTOMER
        return super().save_user(request, user, form, commit=commit)
