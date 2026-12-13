from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "apps.core"
    label = "core"
    verbose_name = "Brands and settings"

    def ready(self):
        from .images import connect_signals

        connect_signals()
