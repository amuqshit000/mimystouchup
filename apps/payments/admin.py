"""Read-only: payments are submitted, verified and refunded through the dashboard commands,
which lock the order, keep the totals consistent and write audit entries."""

from django.contrib import admin

from apps.billing.admin import ReadOnlyAdmin

from .models import Allocation, BookingReceipt, Obligation, Payment, Refund


@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ("order", "method", "reference", "amount_paisa", "status", "submitted_at",
                    "reviewed_by")
    list_filter = ("status", "method")
    search_fields = ("reference", "order__request__reference")


@admin.register(Obligation)
class ObligationAdmin(ReadOnlyAdmin):
    list_display = ("order", "kind", "method", "amount_paisa", "status", "created_at")
    list_filter = ("status", "kind")


@admin.register(Allocation)
class AllocationAdmin(ReadOnlyAdmin):
    list_display = ("payment", "obligation", "amount_paisa", "created_at")


@admin.register(Refund)
class RefundAdmin(ReadOnlyAdmin):
    list_display = ("order", "amount_paisa", "method", "reference", "recorded_by", "created_at")


@admin.register(BookingReceipt)
class BookingReceiptAdmin(ReadOnlyAdmin):
    list_display = ("invoice", "amount_paisa", "method", "received_on", "recorded_by",
                    "voided_at")
