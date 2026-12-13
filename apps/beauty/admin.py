from django.contrib import admin

from apps.core.admin_site import StaffContentAdmin

from .models import Appointment, Artist, GalleryItem, Reservation, Service, TravelArea


@admin.register(Service)
class ServiceAdmin(StaffContentAdmin):
    list_display = ("name_en", "category", "starting_price_paisa", "is_published", "sort_order")
    list_filter = ("category", "is_published")
    list_editable = ("is_published", "sort_order")
    prepopulated_fields = {"slug": ("name_en",)}
    search_fields = ("name_en", "name_bn")


@admin.register(GalleryItem)
class GalleryItemAdmin(StaffContentAdmin):
    list_display = ("title_en", "category", "is_published", "is_featured", "sort_order")
    list_filter = ("category", "is_published", "is_featured")
    list_editable = ("is_published", "is_featured", "sort_order")


@admin.register(TravelArea)
class TravelAreaAdmin(StaffContentAdmin):
    list_display = ("name_en", "name_bn", "is_active", "sort_order")


@admin.register(Artist)
class ArtistAdmin(StaffContentAdmin):
    list_display = ("display_name", "user", "is_active", "is_default")


@admin.register(Reservation)
class ReservationAdmin(StaffContentAdmin):
    list_display = ("__str__", "artist", "kind", "is_active", "private_note")
    list_filter = ("kind", "is_active", "artist")
    readonly_fields = ("kind",)

    def has_add_permission(self, request):
        return False  # blocks are added on the dashboard calendar, bookings by confirmation

    def has_change_permission(self, request, obj=None):
        # Bookings are changed only through confirm / cancel so the invoice stays consistent.
        if obj is not None and obj.kind == Reservation.Kind.APPOINTMENT:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False  # deactivate instead, so history is kept


@admin.register(Appointment)
class AppointmentAdmin(StaffContentAdmin):
    list_display = ("__str__", "starts_at", "ends_at", "status", "artist")
    list_filter = ("status", "artist")
    readonly_fields = [f.name for f in Appointment._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
