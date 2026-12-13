from django.contrib import admin

from apps.core.admin_site import OwnerOnlyAdmin

from .models import OutboxMessage


@admin.register(OutboxMessage)
class OutboxMessageAdmin(OwnerOnlyAdmin):
    list_display = ("created_at", "template", "recipient_email", "status", "attempts", "sent_at")
    list_filter = ("status", "template")
    search_fields = ("recipient_email", "event_key")
    readonly_fields = [f.name for f in OutboxMessage._meta.fields]
