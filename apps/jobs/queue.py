"""Database-backed job queue.

    enqueue("moderate_photo", {"photo_id": 1}, dedupe_key="moderate:1")

Call enqueue inside the same transaction as the business change that needs the job, so the job
exists if and only if the change committed. Handlers are registered with @handler("kind").
Claiming uses SELECT ... FOR UPDATE SKIP LOCKED with a lease, so several workers can run safely
and a crashed worker's jobs are picked up again once the lease expires.
"""

import logging
import traceback
from collections.abc import Callable
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Job

log = logging.getLogger(__name__)

HANDLERS: dict[str, Callable[[dict], None]] = {}
PERIODIC: list[tuple[str, int, Callable[[], None]]] = []
LEASE = timedelta(minutes=5)


class RetryLater(Exception):  # noqa: N818
    """Raise from a handler to retry without counting it as an error in the logs."""


def handler(kind: str):
    def register(fn):
        HANDLERS[kind] = fn
        return fn

    return register


def periodic(name: str, every_seconds: int):
    """Housekeeping functions the worker runs on an interval (e.g. expiring quotes)."""

    def register(fn):
        PERIODIC.append((name, every_seconds, fn))
        return fn

    return register


def enqueue(kind: str, payload: dict | None = None, *, dedupe_key: str | None = None,
            run_after=None, max_attempts: int = 5) -> Job | None:
    """Queue a job. With a dedupe_key, a second enqueue of the same key is ignored."""
    defaults = {"kind": kind, "payload": payload or {}, "run_after": run_after or timezone.now(),
                "max_attempts": max_attempts}
    if dedupe_key is None:
        return Job.objects.create(**defaults)
    job, _created = Job.objects.get_or_create(dedupe_key=dedupe_key, defaults=defaults)
    return job


def backoff(attempts: int) -> timedelta:
    return timedelta(seconds=min(30 * 2 ** max(attempts - 1, 0), 3600))


def claim_jobs(limit: int = 10) -> list[Job]:
    now = timezone.now()
    with transaction.atomic():
        jobs = list(
            Job.objects.select_for_update(skip_locked=True)
            .filter(Q(status=Job.Status.QUEUED, run_after__lte=now)
                    | Q(status=Job.Status.RUNNING, lease_until__lt=now))
            .order_by("run_after", "pk")[:limit]
        )
        for job in jobs:
            job.status = Job.Status.RUNNING
            job.attempts += 1
            job.lease_until = now + LEASE
            job.save(update_fields=["status", "attempts", "lease_until"])
    return jobs


def run_job(job: Job) -> None:
    fn = HANDLERS.get(job.kind)
    try:
        if fn is None:
            raise RuntimeError(f"No handler registered for job kind {job.kind!r}")
        fn(job.payload)
    except Exception as exc:
        retryable = job.attempts < job.max_attempts
        if not retryable:
            log.error("Job %s failed for good after %s attempts: %s", job, job.attempts, exc)
        elif not isinstance(exc, RetryLater):
            log.warning("Job %s failed (attempt %s): %s", job, job.attempts, exc)
        Job.objects.filter(pk=job.pk).update(
            status=Job.Status.QUEUED if retryable else Job.Status.FAILED,
            run_after=timezone.now() + backoff(job.attempts),
            lease_until=None,
            last_error=traceback.format_exc()[-4000:],
            finished_at=None if retryable else timezone.now(),
        )
        return
    Job.objects.filter(pk=job.pk).update(status=Job.Status.DONE, lease_until=None,
                                         finished_at=timezone.now(), last_error="")
