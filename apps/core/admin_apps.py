from django.contrib.admin.apps import AdminConfig


class SystemAdminConfig(AdminConfig):
    """Django's admin with role-based access instead of is_superuser."""

    default_site = "apps.core.admin_site.SystemAdminSite"
