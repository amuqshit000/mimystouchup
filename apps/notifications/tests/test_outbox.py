from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from apps.notifications.models import OutboxMessage
from apps.notifications.outbox import (
    SKIP_CHECKS,
    coalesce_window,
    queue_email,
    send_due_emails,
    supersede_pending,
)

pytestmark = pytest.mark.django_db


def generic(user, key="evt:1", **extra):
    return queue_email(key, user, "generic", {"subject": "Hi", "body": "Body text"}, **extra)


def test_same_event_and_recipient_queues_once(customer):
    generic(customer)
    generic(customer)
    assert OutboxMessage.objects.count() == 1


def test_send_due_emails_sends_and_marks_sent(customer):
    generic(customer)
    assert send_due_emails() == 1
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [customer.email]
    assert mail.outbox[0].subject == "Hi"
    assert "Body text" in mail.outbox[0].body
    assert mail.outbox[0].alternatives  # HTML part
    assert OutboxMessage.objects.get().status == OutboxMessage.Status.SENT
    assert send_due_emails() == 0  # never sent twice


def test_rendered_in_recipient_language(customer):
    customer.profile.preferred_language = "bn"
    customer.profile.save()
    generic(customer)
    send_due_emails()
    assert "Hello" not in mail.outbox[0].body
    assert customer.get_short_name() in mail.outbox[0].body


def test_failed_send_is_retried_later(customer):
    generic(customer)
    with mock.patch("apps.notifications.outbox.EmailMultiAlternatives.send",
                    side_effect=OSError("smtp down")):
        send_due_emails()
    row = OutboxMessage.objects.get()
    assert row.status == OutboxMessage.Status.PENDING
    assert row.available_at > timezone.now() and "smtp down" in row.last_error
    OutboxMessage.objects.update(available_at=timezone.now())
    send_due_emails()
    assert OutboxMessage.objects.get().status == OutboxMessage.Status.SENT


def test_supersede_cancels_only_pending(customer):
    generic(customer, key="quote:7:rev1")
    send_due_emails()
    generic(customer, key="quote:7:rev2")
    assert supersede_pending("quote:7:", customer.email) == 1
    assert set(OutboxMessage.objects.values_list("status", flat=True)) == {"sent", "cancelled"}


def test_skip_condition(customer):
    SKIP_CHECKS["always"] = lambda **kw: True
    try:
        generic(customer, skip_if={"always": {}})
        send_due_emails()
    finally:
        SKIP_CHECKS.pop("always")
    assert mail.outbox == []
    assert OutboxMessage.objects.get().status == OutboxMessage.Status.CANCELLED


def test_inactive_user_gets_nothing(customer):
    customer.is_active = False
    customer.save()
    assert generic(customer) is None


def test_coalesce_window_groups_30_minutes():
    base = timezone.now().replace(minute=0, second=0, microsecond=0)
    assert coalesce_window(30, base) == coalesce_window(30, base + timedelta(minutes=29))
    assert coalesce_window(30, base) != coalesce_window(30, base + timedelta(minutes=30))
