from django.apps import AppConfig


class WorkflowConfig(AppConfig):
    name = "apps.workflow"
    label = "workflow"
    verbose_name = "Requests and conversations"

    def ready(self):
        from . import chat  # noqa: F401  (registers the "read" email skip check)
