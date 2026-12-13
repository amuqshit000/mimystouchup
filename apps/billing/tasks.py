"""Periodic billing housekeeping (discovered by apps.jobs)."""

from apps.jobs.queue import periodic

from .quotes import expire_due_quotes


@periodic("expire_quotes", every_seconds=300)
def expire_quotes():
    expire_due_quotes()
