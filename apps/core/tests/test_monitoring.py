"""Phase 12: error monitoring: request IDs, the error page, worker health and failure alerts."""

import logging
import uuid
from datetime import timedelta

import pytest
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.core.ops import server_error
from apps.jobs.models import Job
from apps.jobs.queue import enqueue, handler, run_job

pytestmark = pytest.mark.django_db


def test_every_response_has_a_request_id_and_audit_entries_share_it(client, owner, customer):
    response = client.get("/healthz/")
    assert len(response["X-Request-ID"]) == 32
    passed = client.get("/healthz/", HTTP_X_REQUEST_ID="abc12345-from-proxy")
    assert passed["X-Request-ID"] == "abc12345-from-proxy"
    forged = client.get("/healthz/", HTTP_X_REQUEST_ID="<script>")
    assert forged["X-Request-ID"] != "<script>"
    client.force_login(owner)
    response = client.post(reverse("dashboard:change_role", args=[customer.pk]),
                           {"role": "manager"})
    event = AuditEvent.objects.get(action="user.role_changed")
    assert event.request_id == uuid.UUID(response["X-Request-ID"])


def test_the_error_page_shows_the_reference_without_touching_the_database():
    request = RequestFactory().get("/")
    request.request_id = "f" * 32
    response = server_error(request)
    assert response.status_code == 500
    assert "f" * 32 in response.content.decode()


def test_worker_health_reports_overdue_work(client):
    assert client.get(reverse("worker_health")).json()["status"] == "ok"
    Job.objects.create(kind="x", run_after=timezone.now() - timedelta(hours=1))
    response = client.get(reverse("worker_health"))
    assert response.status_code == 503
    assert response.json()["overdue_jobs"] == 1


def test_a_job_that_fails_for_good_is_reported_as_an_error(caplog):
    @handler("always_fails_for_test")
    def always_fails(payload):
        raise ValueError("boom")

    job = enqueue("always_fails_for_test", max_attempts=1)
    job.attempts = 1
    with caplog.at_level(logging.WARNING, logger="apps.jobs.queue"):
        run_job(job)
    job.refresh_from_db()
    assert job.status == Job.Status.FAILED
    assert any(r.levelno == logging.ERROR and "failed for good" in r.getMessage()
               for r in caplog.records)
