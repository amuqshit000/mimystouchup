import uuid
from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone, translation

from apps.audit.models import AuditEvent
from apps.conftest import image_upload
from apps.core.models import Business
from apps.jobs.models import Job
from apps.jobs.queue import claim_jobs, run_job
from apps.notifications.models import OutboxMessage
from apps.notifications.outbox import send_due_emails
from apps.workflow.chat import post_message, unread_total
from apps.workflow.models import Message, Photo, RequestStatus, Thread
from apps.workflow.services import create_request

pytestmark = pytest.mark.django_db


@pytest.fixture
def touchup(db):
    return Business.objects.get_or_create(slug="touchup", defaults={"name_en": "Mimy's Touchup"})[0]


def new_request(customer, business):
    request, _ = create_request(kind="beauty", business=business, customer=customer,
                                submission_key=uuid.uuid4(), language="en",
                                build_detail=lambda r: None)
    return request


def thread_url(request, name="account:thread"):
    with translation.override("en"):
        return reverse(name, args=[request.reference])


def run_all_jobs():
    for job in claim_jobs(50):
        run_job(job)


# --- access control ---------------------------------------------------------------------------

def test_guest_is_sent_to_sign_in(client, customer, touchup):
    request = new_request(customer, touchup)
    response = client.get(thread_url(request))
    assert response.status_code == 302 and "/auth/login/" in response["Location"]


def test_customers_cannot_reach_each_others_threads(client, customer, other_customer, touchup):
    theirs = new_request(other_customer, touchup)
    client.force_login(customer)
    assert client.get(thread_url(theirs)).status_code == 404
    assert client.get(thread_url(theirs, "account:thread_poll")).status_code == 404
    assert client.post(thread_url(theirs), {"body": "hi"}).status_code == 404
    assert not Message.objects.filter(sender="customer").exists()


def test_staff_pages_are_staff_only(client, customer, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    for name in ("dashboard:inbox", "dashboard:moderation"):
        assert client.get(reverse(name)).status_code == 403
    assert client.get(reverse("dashboard:request_detail",
                              args=[request.reference])).status_code == 403
    assert client.post(reverse("dashboard:request_thread", args=[request.reference]),
                       {"body": "x"}).status_code == 403


# --- posting and notifications -----------------------------------------------------------------

def test_customer_message_notifies_staff_once_after_delay(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    client.post(thread_url(request), {"body": "Is 4pm possible?"})
    client.post(thread_url(request), {"body": "Also my sister"})
    assert Message.objects.filter(sender="customer").count() == 2
    alerts = OutboxMessage.objects.filter(template="chat_unread", recipient_email=manager.email)
    assert alerts.count() == 1  # coalesced
    assert alerts.get().available_at > timezone.now()  # delayed, so a quick read skips it
    OutboxMessage.objects.update(available_at=timezone.now())
    send_due_emails()
    assert len(mail.outbox) == 1
    assert "Is 4pm possible" not in mail.outbox[0].body  # never leaks message content


def test_email_skipped_if_message_already_read(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    client.post(thread_url(request), {"body": "Hello"})
    client.force_login(manager)
    client.get(reverse("dashboard:request_detail", args=[request.reference]))  # reads it
    OutboxMessage.objects.update(available_at=timezone.now())
    send_due_emails()
    assert mail.outbox == []
    assert OutboxMessage.objects.get(template="chat_unread").status == "cancelled"


def test_staff_reply_moves_received_to_discussing_and_emails_customer(
        client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(manager)
    client.post(reverse("dashboard:request_thread", args=[request.reference]),
                {"body": "Yes, 4pm works"})
    request.refresh_from_db()
    assert request.status == RequestStatus.DISCUSSING
    msg = Message.objects.get(sender="staff")
    assert msg.author == manager
    assert OutboxMessage.objects.filter(template="chat_unread",
                                        recipient_email=customer.email).count() == 1


def test_htmx_post_triggers_refresh_and_reports_errors(client, customer, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    ok = client.post(thread_url(request), {"body": "Hi"}, headers={"HX-Request": "true"})
    assert ok.status_code == 200 and ok["HX-Trigger"] == "chat-sent"
    empty = client.post(thread_url(request), {"body": "  "}, headers={"HX-Request": "true"})
    assert "HX-Trigger" not in empty and "Write a message or add a photo" in empty.text


def test_rate_limit(client, customer, touchup, settings):
    settings.CHAT_MESSAGES_PER_MINUTE = 2
    from django.core.cache import cache

    cache.clear()
    request = new_request(customer, touchup)
    client.force_login(customer)
    for i in range(4):
        client.post(thread_url(request), {"body": f"m{i}"}, headers={"HX-Request": "true"})
    assert Message.objects.filter(sender="customer").count() == 2


# --- polling and unread -------------------------------------------------------------------------

def test_poll_returns_only_new_messages_and_marks_read(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    thread = request.thread
    first = post_message(thread=thread, author=manager, body="First")
    client.force_login(customer)
    assert unread_total(customer) == 1
    poll = client.get(thread_url(request, "account:thread_poll") + f"?after={first.pk}")
    assert "First" not in poll.text and 'id="chat-poller"' in poll.text
    post_message(thread=thread, author=manager, body="Second")
    poll = client.get(thread_url(request, "account:thread_poll") + f"?after={first.pk}")
    assert "Second" in poll.text and 'hx-swap-oob="beforeend:#message-list"' in poll.text
    assert unread_total(customer) == 0


def test_unread_badge_in_header(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    post_message(thread=request.thread, author=manager, body="Hello there")
    client.force_login(customer)
    with translation.override("en"):
        page = client.get(reverse("core:home"))
    assert "1 unread message" in page.text


def test_customer_inbox_lists_own_threads(client, customer, other_customer, touchup):
    mine = new_request(customer, touchup)
    theirs = new_request(other_customer, touchup)
    client.force_login(customer)
    with translation.override("en"):
        page = client.get(reverse("account:messages")).text
    assert mine.reference in page and theirs.reference not in page


# --- photos -------------------------------------------------------------------------------------

def _chat_photo(client, user, request):
    client.post(thread_url(request), {"body": "", "photos": [image_upload("dress.jpg")]})
    return Photo.objects.latest("pk")


def test_photo_privacy_through_its_lifecycle(client, customer, other_customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    photo = _chat_photo(client, customer, request)
    url = photo.get_url()
    assert not url.startswith("/media/")
    assert photo.status == Photo.Status.PENDING

    assert client.get(url).status_code == 404  # not even the owner before approval
    client.force_login(manager)
    staff_view = client.get(url)
    assert staff_view.status_code == 200 and staff_view["Content-Type"] == "image/jpeg"

    Photo.objects.filter(pk=photo.pk).update(status=Photo.Status.APPROVED)
    client.force_login(customer)
    ok = client.get(url)
    assert ok.status_code == 200
    assert ok["Cache-Control"] == "private, no-store"
    assert b"SecretCameraMaker" not in b"".join(ok.streaming_content)

    client.force_login(other_customer)
    assert client.get(url).status_code == 404  # another customer, even when approved
    client.logout()
    assert client.get(url).status_code == 302  # guests must sign in


def test_guessing_random_photo_ids_finds_nothing(client, customer):
    client.force_login(customer)
    assert client.get(reverse("workflow:photo", args=[uuid.uuid4()])).status_code == 404


def test_moderation_default_holds_for_staff_review(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    photo = _chat_photo(client, customer, request)
    run_all_jobs()
    photo.refresh_from_db()
    assert photo.status == Photo.Status.HELD
    assert OutboxMessage.objects.filter(template="staff_photo_review",
                                        recipient_email=manager.email).exists()


def test_moderation_approve_adapter(client, customer, touchup, settings):
    settings.INTEGRATIONS = {**settings.INTEGRATIONS,
                             "MODERATION_ADAPTER": "apps.integrations.moderation.ApproveAllAdapter"}
    request = new_request(customer, touchup)
    client.force_login(customer)
    photo = _chat_photo(client, customer, request)
    run_all_jobs()
    photo.refresh_from_db()
    assert photo.status == Photo.Status.APPROVED
    assert client.get(photo.get_url()).status_code == 200


class BrokenScanner:
    def classify(self, data):
        raise TimeoutError("scanner timed out")


def test_scanner_outage_keeps_photo_private_and_text_flowing(client, customer, touchup,
                                                             settings):
    settings.INTEGRATIONS = {**settings.INTEGRATIONS,
                             "MODERATION_ADAPTER": "apps.workflow.tests.test_chat.BrokenScanner"}
    request = new_request(customer, touchup)
    client.force_login(customer)
    client.post(thread_url(request), {"body": "Here's my dress",
                                      "photos": [image_upload("dress.jpg")]})
    run_all_jobs()
    photo = Photo.objects.get()
    assert photo.status == Photo.Status.HELD and photo.moderation_reason == "scanner unavailable"
    assert Message.objects.get(sender="customer").body == "Here's my dress"
    assert client.get(photo.get_url()).status_code == 404
    assert Job.objects.get().status == Job.Status.DONE  # handled, not retried forever


def test_staff_review_approves_or_rejects_with_audit(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    first, second = _chat_photo(client, customer, request), _chat_photo(client, customer, request)
    client.force_login(manager)
    assert client.get(reverse("dashboard:moderation")).status_code == 200
    client.post(reverse("dashboard:moderate", args=[first.uuid]), {"decision": "approve"})
    client.post(reverse("dashboard:moderate", args=[second.uuid]),
                {"decision": "reject", "reason": "Unrelated image"})
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.status == Photo.Status.APPROVED and first.reviewed_by == manager
    assert second.status == Photo.Status.REJECTED
    assert AuditEvent.objects.filter(action="photo.moderated").count() == 2
    client.force_login(customer)
    page = client.get(thread_url(request)).text
    assert "This photo wasn't accepted" in page


def test_poll_refreshes_message_once_photo_is_decided(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(customer)
    photo = _chat_photo(client, customer, request)
    msg = photo.message
    poll_url = thread_url(request, "account:thread_poll") + f"?after={msg.pk}&pending={msg.pk}"
    assert f'id="msg-{msg.pk}"' not in client.get(poll_url).text  # still waiting
    Photo.objects.filter(pk=photo.pk).update(status=Photo.Status.APPROVED)
    refreshed = client.get(poll_url).text
    assert f'id="msg-{msg.pk}"' in refreshed and 'hx-swap-oob="outerHTML"' in refreshed


# --- staff inbox and takeover ------------------------------------------------------------------

def test_inbox_shows_brand_and_filters(client, customer, manager, touchup):
    ferry = Business.objects.get_or_create(slug="ferry", defaults={"name_en": "Ferry"})[0]
    a = new_request(customer, touchup)
    b = new_request(customer, ferry)
    client.force_login(manager)
    page = client.get(reverse("dashboard:inbox")).text
    assert a.reference in page and b.reference in page
    assert "Mimy&#x27;s Touchup" in page and "Ferry" in page
    only_ferry = client.get(reverse("dashboard:inbox") + "?brand=ferry").text
    assert b.reference in only_ferry and a.reference not in only_ferry


def test_takeover_pauses_automatic_replies(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    Thread.objects.filter(pk=request.thread.pk).update(needs_human=True)
    before = request.thread.revision
    client.force_login(manager)
    client.post(reverse("dashboard:request_action", args=[request.reference]),
                {"action": "take_over"})
    thread = Thread.objects.get(pk=request.thread.pk)
    assert thread.staff_owner == manager and thread.ai_paused and not thread.needs_human
    assert thread.revision == before + 1
    assert thread.messages.filter(body__icontains="joined").exists()


def test_staff_decline_notifies_once_and_closes(client, customer, manager, touchup):
    request = new_request(customer, touchup)
    client.force_login(manager)
    url = reverse("dashboard:request_action", args=[request.reference])
    client.post(url, {"action": "decline", "reason": "Fully booked that week"})
    client.post(url, {"action": "decline", "reason": "again"})
    request.refresh_from_db()
    assert request.status == RequestStatus.DECLINED
    assert OutboxMessage.objects.filter(template="request_status").count() == 1
    assert AuditEvent.objects.filter(action="request.declined").count() == 1
    client.force_login(manager)
    staff_page = client.get(reverse("dashboard:request_detail", args=[request.reference])).text
    assert "This conversation is closed" in staff_page


def test_expired_outbox_lease_reclaimed(customer, touchup):
    from apps.notifications.outbox import claim_emails, queue_email

    queue_email("x:1", customer, "generic", {"subject": "s", "body": "b"})
    claim_emails()
    OutboxMessage.objects.update(lease_until=timezone.now() - timedelta(seconds=1))
    assert len(claim_emails()) == 1
