"""Registers the assistant's background job (discovered by apps.jobs)."""

from apps.jobs.queue import handler

from .service import assistant_reply  # noqa: F401


@handler("assistant_evaluate")
def assistant_evaluate(payload):
    from apps.accounts.models import User

    from .evaluation import run_evaluation

    run_evaluation(run_by=User.objects.filter(pk=payload.get("user_id")).first())
