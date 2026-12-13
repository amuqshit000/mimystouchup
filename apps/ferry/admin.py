from django.contrib import admin

from apps.core.admin_site import StaffContentAdmin

from .models import (
    DeliveryZone,
    FerryRequest,
    FerryRequestLine,
    MeasurementField,
    OptionGroup,
    OptionValue,
    Product,
    ProductImage,
)


class StaffInline:
    def _allowed(self, request):
        return bool(request.user.is_active and getattr(request.user, "is_business_staff", False))

    def has_view_permission(self, request, obj=None):
        return self._allowed(request)

    def has_add_permission(self, request, obj=None):
        return self._allowed(request)

    def has_change_permission(self, request, obj=None):
        return self._allowed(request)

    def has_delete_permission(self, request, obj=None):
        return self._allowed(request)


class ProductImageInline(StaffInline, admin.TabularInline):
    model = ProductImage
    extra = 0


class OptionGroupInline(StaffInline, admin.TabularInline):
    model = OptionGroup
    extra = 0
    show_change_link = True


class MeasurementFieldInline(StaffInline, admin.TabularInline):
    model = MeasurementField
    extra = 0


class OptionValueInline(StaffInline, admin.TabularInline):
    model = OptionValue
    extra = 0


@admin.register(Product)
class ProductAdmin(StaffContentAdmin):
    list_display = ("name_en", "category", "availability", "base_price_paisa", "is_listed",
                    "is_featured")
    list_filter = ("category", "availability", "is_listed")
    list_editable = ("is_listed", "is_featured")
    prepopulated_fields = {"slug": ("name_en",)}
    inlines = [ProductImageInline, OptionGroupInline, MeasurementFieldInline]


@admin.register(OptionGroup)
class OptionGroupAdmin(StaffContentAdmin):
    list_display = ("product", "name_en", "kind", "is_required")
    inlines = [OptionValueInline]


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(StaffContentAdmin):
    list_display = ("name_en", "name_bn", "fee_paisa", "is_active", "sort_order")
    list_editable = ("fee_paisa", "is_active", "sort_order")


class FerryRequestLineInline(StaffInline, admin.TabularInline):
    model = FerryRequestLine
    extra = 0
    can_delete = False
    fields = ("product_name_en", "options_en", "quantity", "unit_price_paisa",
              "line_total_paisa", "price_is_starting")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(FerryRequest)
class FerryRequestAdmin(StaffContentAdmin):
    """Read-only: requests are snapshots of what the customer sent."""

    list_display = ("request", "channel", "delivery_area_en", "total_paisa")
    list_filter = ("channel",)
    search_fields = ("request__reference",)
    readonly_fields = [f.name for f in FerryRequest._meta.fields]
    inlines = [FerryRequestLineInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
