"""Read-only records: quotes and invoices are issued and changed only through the dashboard
commands, which keep history, audit entries and emails consistent."""

from django.contrib import admin

from apps.core.admin_site import StaffContentAdmin

from .models import Invoice, InvoiceLine, Quote, QuoteAcceptance, QuoteLine


class ReadOnlyAdmin(StaffContentAdmin):
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class QuoteLineInline(admin.TabularInline):
    model = QuoteLine
    extra = 0
    can_delete = False
    readonly_fields = ("kind", "description_en", "description_bn", "quantity",
                       "unit_price_paisa", "amount_paisa")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


class InvoiceLineInline(QuoteLineInline):
    model = InvoiceLine


@admin.register(Quote)
class QuoteAdmin(ReadOnlyAdmin):
    list_display = ("__str__", "status", "total_paisa", "starts_at", "valid_until", "created_at")
    list_filter = ("status",)
    search_fields = ("request__reference",)
    readonly_fields = [f.name for f in Quote._meta.fields]
    inlines = [QuoteLineInline]


@admin.register(QuoteAcceptance)
class QuoteAcceptanceAdmin(ReadOnlyAdmin):
    list_display = ("quote", "accepted_by", "accepted_at")
    readonly_fields = [f.name for f in QuoteAcceptance._meta.fields]


@admin.register(Invoice)
class InvoiceAdmin(ReadOnlyAdmin):
    list_display = ("reference", "customer_name", "total_paisa", "status", "issued_at")
    list_filter = ("status", "business")
    search_fields = ("reference", "request__reference", "customer_email")
    readonly_fields = [f.name for f in Invoice._meta.fields]
    inlines = [InvoiceLineInline]
