from django.contrib import admin
from django.contrib.admin import AdminSite


class SystemAdminSite(AdminSite):
    """Built-in admin at /system-admin/. Business staff (manager, owner) only; per-model
    permissions are decided by role in StaffContentAdmin / OwnerOnlyAdmin."""

    site_header = "Mimy's Touchup · System admin"
    site_title = "System admin"
    index_title = "Content and settings"

    def has_permission(self, request):
        user = request.user
        return bool(user.is_active and getattr(user, "is_business_staff", False))


class StaffContentAdmin(admin.ModelAdmin):
    """Editable by the business manager and the owner."""

    def _allowed(self, request):
        return bool(request.user.is_active and getattr(request.user, "is_business_staff", False))

    def has_module_permission(self, request):
        return self._allowed(request)

    def has_view_permission(self, request, obj=None):
        return self._allowed(request)

    def has_add_permission(self, request):
        return self._allowed(request)

    def has_change_permission(self, request, obj=None):
        return self._allowed(request)

    def has_delete_permission(self, request, obj=None):
        return self._allowed(request)


class OwnerOnlyAdmin(StaffContentAdmin):
    """Global settings, roles and integration configuration: owner only."""

    def _allowed(self, request):
        return bool(request.user.is_active and getattr(request.user, "is_owner", False))
