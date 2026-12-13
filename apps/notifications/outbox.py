"""Queue and send emails.

    queue_email("enquiry-received:42", user, "enquiry_received", {"reference": "MT-2026-00001"})

Always call queue_email inside the transaction that commits the business change. The worker
(manage.py run_worker) sends pending emails; templates live in templates/emails/<name>.txt,
<name>.html (optional) and <name>_subject.txt and are rendered in the recipient's language.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.template import TemplateDoesNotExist
from django.template.loader import render_to_string
from django.utils import timezone, translation

from .models import OutboxMessage

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 6
LEASE = timedelta(minutes=5)


def user_language(user) -> str:
    profile = getattr(user, "profile", None)
    language = getattr(profile, "preferred_language", None) or "en"
    return language if language in dict(settings.LANGUAGES) else "en"


def customer_link(user, obj, suffix: str = "") -> str:
    """obj.get_absolute_url() in the language the email to `user` is written in, so the link
    opens the page in the same language whoever triggered the email (customer or staff)."""
    with translation.override(user_language(user)):
        return obj.get_absolute_url() + suffix


def coalesce_window(minutes: int | None = None, now=None) -> int:
    """Index of the current N-minute window; put it in event keys to coalesce emails."""
    minutes = minutes or settings.CHAT_EMAIL_COALESCE_MINUTES
    now = now or timezone.now()
    return int(now.timestamp() // (minutes * 60))


def queue_email(event_key: str, user, template: str, context: dict | None = None, *,
                language: str | None = None, available_at=None,
                skip_if: dict | None = None) -> OutboxMessage | None:
    if not user or not user.email or not user.is_active:
        return None
    message, _created = OutboxMessage.objects.get_or_create(
        event_key=event_key[:200], recipient_email=user.email,
        defaults={
            "recipient": user,
            "language": language or user_language(user),
            "template": template,
            "context": context or {},
            "skip_if": skip_if or {},
            "available_at": available_at or timezone.now(),
        },
    )
    return message


def supersede_pending(event_prefix: str, recipient_email: str | None = None) -> int:
    """Cancel queued emails that a newer event replaces (e.g. an older quote notice)."""
    qs = OutboxMessage.objects.filter(status=OutboxMessage.Status.PENDING,
                                      event_key__startswith=event_prefix)
    if recipient_email:
        qs = qs.filter(recipient_email=recipient_email)
    return qs.update(status=OutboxMessage.Status.CANCELLED, note="superseded")


def staff_recipients(business=None):
    """Who gets staff alerts: the business manager(s); the owner if there is no manager."""
    from apps.accounts.models import Role, User

    managers = list(User.objects.filter(role=Role.MANAGER, is_active=True))
    return managers or list(User.objects.filter(role=Role.OWNER, is_active=True))


# --- sending ----------------------------------------------------------------------------------

SKIP_CHECKS = {}


def skip_check(name):
    def register(fn):
        SKIP_CHECKS[name] = fn
        return fn

    return register


def should_skip(message: OutboxMessage) -> str:
    for name, params in (message.skip_if or {}).items():
        check = SKIP_CHECKS.get(name)
        if check and check(**params):
            return name
    return ""


def render(message: OutboxMessage) -> tuple[str, str, str | None]:
    context = {**message.context, "site_url": settings.SITE_URL,
               "recipient_name": (message.recipient.get_short_name()
                                  if message.recipient else "")}
    with translation.override(message.language):
        subject = render_to_string(f"emails/{message.template}_subject.txt", context)
        subject = " ".join(subject.split())
        text = render_to_string(f"emails/{message.template}.txt", context)
        try:
            html = render_to_string(f"emails/{message.template}.html", context)
        except TemplateDoesNotExist:
            html = None
    return subject, text, html


def claim_emails(limit: int = 20) -> list[OutboxMessage]:
    now = timezone.now()
    with transaction.atomic():
        rows = list(
            OutboxMessage.objects.select_for_update(skip_locked=True)
            .filter(status__in=[OutboxMessage.Status.PENDING, OutboxMessage.Status.SENDING],
                    available_at__lte=now)
            .exclude(status=OutboxMessage.Status.SENDING, lease_until__gte=now)
            .order_by("available_at", "pk")[:limit]
        )
        for row in rows:
            row.status = OutboxMessage.Status.SENDING
            row.attempts += 1
            row.lease_until = now + LEASE
            row.save(update_fields=["status", "attempts", "lease_until"])
    return rows


def send_one(message: OutboxMessage) -> None:
    reason = should_skip(message)
    if reason:
        OutboxMessage.objects.filter(pk=message.pk).update(
            status=OutboxMessage.Status.CANCELLED, note=f"skipped: {reason}", lease_until=None)
        return
    try:
        subject, text, html = render(message)
        email = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL,
                                       [message.recipient_email])
        if html:
            email.attach_alternative(html, "text/html")
        email.send()
    except Exception as exc:  # delivery is best effort; retry with backoff
        log.warning("Email %s failed (attempt %s): %s", message.pk, message.attempts, exc)
        final = message.attempts >= MAX_ATTEMPTS
        if final:
            log.error("Email %s (%s) could not be sent after %s attempts: %s", message.pk,
                      message.template, message.attempts, exc)
        OutboxMessage.objects.filter(pk=message.pk).update(
            status=OutboxMessage.Status.FAILED if final else OutboxMessage.Status.PENDING,
            available_at=timezone.now() + timedelta(seconds=60 * 2 ** message.attempts),
            last_error=str(exc)[:2000], lease_until=None)
        return
    OutboxMessage.objects.filter(pk=message.pk).update(
        status=OutboxMessage.Status.SENT, sent_at=timezone.now(), lease_until=None,
        last_error="")


def send_due_emails(limit: int = 20) -> int:
    rows = claim_emails(limit)
    for row in rows:
        send_one(row)
    return len(rows)
