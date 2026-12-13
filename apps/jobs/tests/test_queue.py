from datetime import timedelta

import pytest
from django.utils import timezone

from apps.jobs.models import Job
from apps.jobs.queue import HANDLERS, RetryLater, claim_jobs, enqueue, run_job

pytestmark = pytest.mark.django_db

CALLS = []


@pytest.fixture(autouse=True)
def handlers():
    CALLS.clear()
    HANDLERS["test.ok"] = lambda payload: CALLS.append(payload)

    def boom(payload):
        raise ValueError("boom")

    def later(payload):
        raise RetryLater

    HANDLERS["test.boom"] = boom
    HANDLERS["test.later"] = later
    yield
    for key in ("test.ok", "test.boom", "test.later"):
        HANDLERS.pop(key, None)


def test_dedupe_key_queues_once():
    a = enqueue("test.ok", {"n": 1}, dedupe_key="same")
    b = enqueue("test.ok", {"n": 2}, dedupe_key="same")
    assert a.pk == b.pk
    assert Job.objects.count() == 1


def test_claim_and_run_marks_done():
    enqueue("test.ok", {"n": 1})
    jobs = claim_jobs()
    assert len(jobs) == 1 and jobs[0].status == Job.Status.RUNNING
    assert claim_jobs() == []  # leased: not claimed twice
    run_job(jobs[0])
    job = Job.objects.get()
    assert job.status == Job.Status.DONE and CALLS == [{"n": 1}]


def test_failure_retries_with_backoff_then_fails():
    enqueue("test.boom", max_attempts=2)
    job = claim_jobs()[0]
    run_job(job)
    job.refresh_from_db()
    assert job.status == Job.Status.QUEUED and job.run_after > timezone.now()
    assert "boom" in job.last_error
    Job.objects.update(run_after=timezone.now())
    run_job(claim_jobs()[0])
    job.refresh_from_db()
    assert job.status == Job.Status.FAILED and job.attempts == 2


def test_retry_later_is_retried():
    enqueue("test.later")
    run_job(claim_jobs()[0])
    assert Job.objects.get().status == Job.Status.QUEUED


def test_expired_lease_is_reclaimed():
    enqueue("test.ok")
    claim_jobs()  # worker "crashes" without finishing
    Job.objects.update(lease_until=timezone.now() - timedelta(seconds=1))
    jobs = claim_jobs()
    assert len(jobs) == 1 and jobs[0].attempts == 2


def test_future_jobs_wait():
    enqueue("test.ok", run_after=timezone.now() + timedelta(hours=1))
    assert claim_jobs() == []


def test_unknown_kind_fails_safely():
    enqueue("nope", max_attempts=1)
    run_job(claim_jobs()[0])
    assert Job.objects.get().status == Job.Status.FAILED
