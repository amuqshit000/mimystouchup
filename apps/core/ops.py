"""Operational endpoints."""

from datetime import timedelta

from django.db import connection
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@require_GET
@never_cache
def healthz(request):
    """For uptime monitors and the container health check: 200 when the database answers."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:  # noqa: BLE001 - any database failure means unhealthy
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


# Work waiting longer than this means the worker is stopped or stuck.
WORKER_LATE = timedelta(minutes=15)


@require_GET
@never_cache
def worker_health(request):
    """For an uptime monitor (not the container health check): 503 when background work is
    overdue, i.e. the worker isn't running. Counts only, nothing private."""
    from apps.jobs.models import Job
    from apps.notifications.models import OutboxMessage

    late = timezone.now() - WORKER_LATE
    overdue_jobs = Job.objects.filter(status=Job.Status.QUEUED, run_after__lt=late).count()
    overdue_emails = OutboxMessage.objects.filter(status=OutboxMessage.Status.PENDING,
                                                  available_at__lt=late).count()
    since = timezone.now() - timedelta(days=1)
    failed = {"jobs": Job.objects.filter(status=Job.Status.FAILED,
                                         finished_at__gte=since).count(),
              "emails": OutboxMessage.objects.filter(status=OutboxMessage.Status.FAILED,
                                                     created_at__gte=since).count()}
    ok = not (overdue_jobs or overdue_emails)
    return JsonResponse({"status": "ok" if ok else "late", "overdue_jobs": overdue_jobs,
                         "overdue_emails": overdue_emails, "failed_last_24h": failed},
                        status=200 if ok else 503)


def server_error(request):
    """The 500 page, with the request ID so a report can be matched to the log. Uses no
    database or context processors: something has already gone wrong."""
    from django.http import HttpResponseServerError
    from django.template import loader

    request_id = getattr(request, "request_id", "")
    return HttpResponseServerError(loader.get_template("500.html").render(
        {"request_id": request_id}))
