"""Background worker: sends queued emails, runs jobs and periodic housekeeping.

    uv run manage.py run_worker          # keep running (development: a second terminal)
    uv run manage.py run_worker --once   # process what's due, then exit (tests, cron)
"""

import logging
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.jobs.queue import PERIODIC, claim_jobs, run_job
from apps.notifications.outbox import send_due_emails

log = logging.getLogger(__name__)


def run_periodic(last_run: dict, now: float, force: bool = False) -> None:
    for name, every, fn in PERIODIC:
        if force or now - last_run.get(name, 0) >= every:
            last_run[name] = now
            try:
                fn()
            except Exception:
                log.exception("Periodic task %s failed", name)


def process_once(last_run: dict | None = None, force_periodic: bool = False) -> int:
    done = 0
    for job in claim_jobs():
        run_job(job)
        done += 1
    done += send_due_emails()
    run_periodic(last_run if last_run is not None else {}, time.time(), force=force_periodic)
    return done


class Command(BaseCommand):
    help = "Send queued emails and run background jobs."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process due work and exit.")
        parser.add_argument("--sleep", type=float, default=2.0,
                            help="Seconds to wait when there is nothing to do.")

    def handle(self, *args, once=False, sleep=2.0, **options):
        if once:
            count = process_once(force_periodic=True)
            self.stdout.write(f"Processed {count} item(s).")
            return
        self.stdout.write("Worker started. Press Ctrl+C to stop.")
        last_run: dict = {}
        try:
            while True:
                close_old_connections()
                if not process_once(last_run):
                    time.sleep(sleep)
        except KeyboardInterrupt:
            self.stdout.write("Worker stopped.")
