from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.audit.models import AuditEvent
from apps.core.admin_site import OwnerOnlyAdmin

from .models import CustomerProfile, User


class ProfileInline(admin.StackedInline):
    model = CustomerProfile
    can_delete = False

    def has_view_permission(self, request, obj=None):
        return request.user.is_owner

    has_change_permission = has_view_permission
    has_add_permission = has_view_permission


@admin.register(User)
class UserAdmin(OwnerOnlyAdmin, DjangoUserAdmin):
    """Users and roles: owner only."""

    ordering = ("email",)
    list_display = ("email", "full_name", "phone", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active")
    search_fields = ("email", "full_name", "phone")
    readonly_fields = ("last_login", "date_joined", "is_staff")
    inlines = [ProfileInline]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Contact", {"fields": ("full_name", "phone")}),
        ("Access", {"fields": ("role", "is_active", "is_staff")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("email", "full_name", "phone", "role", "password1", "password2")}),
    )
    filter_horizontal = ()

    def save_model(self, request, obj, form, change):
        before = None
        if change and obj.pk:
            before = User.objects.filter(pk=obj.pk).values_list("role", flat=True).first()
        super().save_model(request, obj, form, change)
        if before is not None and before != obj.role:
            AuditEvent.record(request, "user.role_changed", obj, before={"role": before},
                              after={"role": obj.role})
