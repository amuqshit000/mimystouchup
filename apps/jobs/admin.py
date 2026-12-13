from django.contrib import admin

from apps.core.admin_site import OwnerOnlyAdmin

from .models import Job


@admin.register(Job)
class JobAdmin(OwnerOnlyAdmin):
    list_display = ("pk", "kind", "status", "attempts", "run_after", "finished_at")
    list_filter = ("status", "kind")
    readonly_fields = [f.name for f in Job._meta.fields]
