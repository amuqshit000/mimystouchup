from django.contrib import admin

from .models import DiscountCode, Redemption


@admin.register(DiscountCode)
class DiscountCodeAdmin(admin.ModelAdmin):
    list_display = ["code", "kind", "percent", "amount_paisa", "is_active", "ends_on"]
    list_filter = ["is_active", "kind", "eligibility"]
    search_fields = ["code", "description"]
    readonly_fields = ["created_by", "created_at", "updated_at"]


@admin.register(Redemption)
class RedemptionAdmin(admin.ModelAdmin):
    list_display = ["code", "order", "customer", "discount_paisa", "created_at", "released_at"]
    readonly_fields = [f.name for f in Redemption._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
