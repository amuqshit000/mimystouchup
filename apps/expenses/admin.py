from django.contrib import admin

from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["spent_on", "business", "category", "description", "amount_paisa"]
    list_filter = ["business", "category", "method"]
    search_fields = ["description", "paid_to", "request__reference"]
    date_hierarchy = "spent_on"
    readonly_fields = ["created_by", "created_at", "updated_at"]
