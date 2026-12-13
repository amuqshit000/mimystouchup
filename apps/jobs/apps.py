from django.apps import AppConfig


class JobsConfig(AppConfig):
    name = "apps.jobs"
    label = "jobs"
    verbose_name = "Background jobs"

    def ready(self):
        # Import every app's job handlers so the worker knows them.
        from django.utils.module_loading import autodiscover_modules

        autodiscover_modules("tasks")
