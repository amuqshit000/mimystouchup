from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["request", "business", "rating", "status", "submitted_at"]
    list_filter = ["business", "status", "rating"]
    search_fields = ["request__reference", "customer__email", "body"]
    readonly_fields = [f.name for f in Review._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
