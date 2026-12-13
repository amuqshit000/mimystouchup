import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone, translation

from apps.audit.models import AuditEvent
from apps.billing.forms import BeautyQuoteForm
from apps.billing.models import Quote, QuoteAcceptance
from apps.billing.quotes import (
    AcceptResult,
    QuoteError,
    accept_quote,
    expire_due_quotes,
    issue_quote,
    request_changes,
)
from apps.notifications.models import OutboxMessage
from apps.notifications.outbox import render
from apps.workflow.commands import customer_cancel
from apps.workflow.models import Message, RequestStatus

from .conftest import local, make_enquiry, quote_input

pytestmark = pytest.mark.django_db
S = RequestStatus


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


# --- issuing ----------------------------------------------------------------------------------

def test_issue_quote_records_revision_lines_status_email_and_audit(quoted, site_content):
    quote = quoted.quotes.get()
    assert quote.revision == 1 and quote.status == Quote.Status.SENT
    assert quote.subtotal_paisa == 2_400_000 and quote.total_paisa == 2_400_000
    assert quote.lines.count() == 1
    assert quoted.status == S.QUOTED
    assert quoted.thread.messages.filter(sender=Message.Sender.SYSTEM,
                                         body__contains="৳24,000").exists()
    email = OutboxMessage.objects.get(event_key=f"quote:{quoted.pk}:1")
    subject, text, _html = render(email)
    assert quoted.reference in subject and "৳24,000" in text
    assert AuditEvent.objects.filter(action="quote.issued", target_id=str(quote.pk)).exists()


def test_same_quote_submission_creates_one_revision(enquiry, manager, site_content, event_day):
    data = quote_input(site_content, event_day)
    first = issue_quote(reference=enquiry.reference, staff=manager, data=data)
    second = issue_quote(reference=enquiry.reference, staff=manager, data=data)
    assert first.pk == second.pk and enquiry.quotes.count() == 1


def test_revision_supersedes_the_live_quote_and_its_queued_notice(quoted, manager,
                                                                  site_content, event_day):
    v2 = issue_quote(reference=quoted.reference, staff=manager,
                     data=quote_input(site_content, event_day, discount=100_000))
    v1 = quoted.quotes.get(revision=1)
    assert v2.revision == 2 and v2.total_paisa == 2_300_000
    assert v1.status == Quote.Status.SUPERSEDED and v2.status == Quote.Status.SENT
    notices = OutboxMessage.objects.filter(event_key__startswith=f"quote:{quoted.pk}:")
    assert notices.get(event_key__endswith=":1").status == OutboxMessage.Status.CANCELLED
    assert notices.get(event_key__endswith=":2").status == OutboxMessage.Status.PENDING


def test_database_allows_only_one_live_quote(quoted, manager):
    v1 = quoted.quotes.get()
    with pytest.raises(IntegrityError), transaction.atomic():
        Quote.objects.create(request=quoted, revision=2, subtotal_paisa=1, total_paisa=1,
                             valid_until=v1.valid_until, created_by=manager)


def test_quotes_are_immutable_once_sent(quoted):
    quote = quoted.quotes.get()
    quote.total_paisa = 1
    with pytest.raises(ValueError):
        quote.save()
    line = quote.lines.get()
    line.unit_price_paisa = 1
    with pytest.raises(ValueError):
        line.save()


def test_closed_requests_cannot_be_quoted(enquiry, customer, manager, site_content, event_day):
    customer_cancel(reference=enquiry.reference, customer=customer)
    with pytest.raises(QuoteError):
        issue_quote(reference=enquiry.reference, staff=manager,
                    data=quote_input(site_content, event_day))


# --- accepting --------------------------------------------------------------------------------

def test_customer_accepts_the_current_revision(quoted, customer):
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=1) == AcceptResult.ACCEPTED
    quoted.refresh_from_db()
    quote = quoted.quotes.get()
    assert quote.status == Quote.Status.ACCEPTED and quote.acceptance.accepted_by == customer
    assert quoted.status == S.ACCEPTED
    assert quoted.customer_status_label() == "Awaiting artist confirmation"
    assert OutboxMessage.objects.filter(event_key=f"staff-quote-accepted:{quote.pk}").exists()


def test_superseded_revision_cannot_be_accepted(quoted, customer, manager, site_content,
                                                event_day):
    issue_quote(reference=quoted.reference, staff=manager,
                data=quote_input(site_content, event_day, discount=50_000))
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=1) == AcceptResult.NOT_CURRENT
    assert not QuoteAcceptance.objects.exists()
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=2) == AcceptResult.ACCEPTED


def test_accepting_twice_is_harmless(quoted, customer):
    accept_quote(reference=quoted.reference, customer=customer, revision=1)
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=1) == AcceptResult.ALREADY_ACCEPTED
    assert QuoteAcceptance.objects.count() == 1
    assert quoted.events.filter(to_status=S.ACCEPTED).count() == 1


def test_another_customer_cannot_accept(quoted, other_customer):
    assert accept_quote(reference=quoted.reference, customer=other_customer,
                        revision=1) == AcceptResult.NOT_FOUND
    assert not QuoteAcceptance.objects.exists()


def test_expired_quote_cannot_be_accepted(quoted, customer):
    Quote.objects.filter(request=quoted).update(valid_until=timezone.now() - timedelta(minutes=1))
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=1) == AcceptResult.EXPIRED
    quoted.refresh_from_db()
    assert quoted.status == S.EXPIRED and quoted.quotes.get().status == Quote.Status.EXPIRED


def test_worker_expires_overdue_quotes_once(quoted):
    Quote.objects.filter(request=quoted).update(valid_until=timezone.now() - timedelta(minutes=1))
    assert expire_due_quotes() == 1
    assert expire_due_quotes() == 0
    quoted.refresh_from_db()
    assert quoted.status == S.EXPIRED
    email = OutboxMessage.objects.get(event_key=f"request-status:{quoted.pk}:expired:1")
    assert "expired" in render(email)[1]


def test_expired_request_can_be_quoted_again(quoted, manager, customer, site_content, event_day):
    Quote.objects.filter(request=quoted).update(valid_until=timezone.now() - timedelta(minutes=1))
    expire_due_quotes()
    issue_quote(reference=quoted.reference, staff=manager,
                data=quote_input(site_content, event_day))
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=2) == AcceptResult.ACCEPTED


def test_request_changes_moves_back_to_discussion(quoted, customer):
    assert request_changes(reference=quoted.reference, customer=customer, revision=1,
                           message="Can we start at 9?")
    quoted.refresh_from_db()
    assert quoted.status == S.DISCUSSING
    assert quoted.quotes.get().status == Quote.Status.CHANGES_REQUESTED
    assert quoted.thread.messages.filter(sender=Message.Sender.CUSTOMER,
                                         body="Can we start at 9?").exists()
    assert accept_quote(reference=quoted.reference, customer=customer,
                        revision=1) == AcceptResult.NOT_CURRENT


def test_cancelling_withdraws_the_live_quote(quoted, customer):
    customer_cancel(reference=quoted.reference, customer=customer)
    assert quoted.quotes.get().status == Quote.Status.WITHDRAWN


# --- staff form ---------------------------------------------------------------------------------

def form_data(enquiry, day, **overrides):
    line = enquiry.beautyenquiry.lines.get()
    data = {"submission_key": str(uuid.uuid4()), "service_date": day.isoformat(),
            "start_time": "10:00", "end_time": "12:00", "travel_before": "0",
            "travel_after": "0", "discount": "0", "valid_until": day.isoformat(),
            f"qty_{line.pk}": "2", f"price_{line.pk}": "12000", "note": ""}
    for n in (1, 2, 3):
        data.update({f"extra_desc_{n}": "", f"extra_qty_{n}": "1", f"extra_price_{n}": ""})
    data.update(overrides)
    return data


def test_form_builds_lines_in_paisa(enquiry, event_day):
    form = BeautyQuoteForm(form_data(enquiry, event_day, discount="500", extra_desc_1="Saree "
                                     "draping", extra_price_1="800"),
                           enquiry=enquiry.beautyenquiry)
    assert form.is_valid(), form.errors
    q = form.quote_input
    assert [line.amount_paisa for line in q.lines] == [2_400_000, 80_000]
    assert q.total_paisa == 2_430_000
    assert q.valid_until == local(event_day, 10)  # never after the appointment starts


@pytest.mark.parametrize(("overrides", "field"), [
    ({"discount": "999999"}, "discount"),
    ({"end_time": "09:00"}, "end_time"),
    ({"extra_desc_1": "", "extra_price_1": "300"}, "extra_desc_1"),
])
def test_form_rejects_bad_terms(enquiry, event_day, overrides, field):
    form = BeautyQuoteForm(form_data(enquiry, event_day, **overrides),
                           enquiry=enquiry.beautyenquiry)
    assert not form.is_valid() and field in form.errors


def test_form_rejects_past_start_and_late_expiry(enquiry, today, event_day):
    form = BeautyQuoteForm(form_data(enquiry, today - timedelta(days=1),
                                     valid_until=today.isoformat()),
                           enquiry=enquiry.beautyenquiry)
    assert not form.is_valid()
    form = BeautyQuoteForm(form_data(enquiry, event_day,
                                     valid_until=(event_day + timedelta(days=1)).isoformat()),
                           enquiry=enquiry.beautyenquiry)
    assert not form.is_valid() and "valid_until" in form.errors


def test_form_needs_a_service(enquiry, event_day):
    line = enquiry.beautyenquiry.lines.get()
    form = BeautyQuoteForm(form_data(enquiry, event_day, **{f"qty_{line.pk}": "0"}),
                           enquiry=enquiry.beautyenquiry)
    assert not form.is_valid() and form.non_field_errors()


def test_travel_enquiry_requires_a_travel_charge(customer, site_content, event_day):
    request = make_enquiry(customer, site_content, event_day, location="travel")
    form = BeautyQuoteForm(form_data(request, event_day), enquiry=request.beautyenquiry)
    assert not form.is_valid() and "travel_fee" in form.errors
    form = BeautyQuoteForm(form_data(request, event_day, travel_fee="1500"),
                           enquiry=request.beautyenquiry)
    assert form.is_valid(), form.errors
    assert form.quote_input.lines[-1].amount_paisa == 150_000


def test_form_rejects_times_overlapping_the_calendar(enquiry, artist, event_day):
    from apps.beauty.models import Reservation

    Reservation.objects.create(artist=artist, kind="block",
                               during=(local(event_day, 8), local(event_day, 9, 30)))
    form = BeautyQuoteForm(form_data(enquiry, event_day, travel_before="60"),
                           enquiry=enquiry.beautyenquiry)
    assert not form.is_valid() and form.conflicts


# --- views ------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["en", "bn"])
def test_staff_sends_a_quote_from_the_dashboard(client, manager, enquiry, event_day, lang):
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    page = client.get(reverse("dashboard:quote_form", args=[enquiry.reference]))
    assert page.status_code == 200
    response = client.post(reverse("dashboard:quote_form", args=[enquiry.reference]),
                           form_data(enquiry, event_day))
    assert response.status_code == 302
    assert enquiry.quotes.count() == 1


def test_customers_cannot_open_staff_quote_pages(client, customer, enquiry, event_day):
    client.force_login(customer)
    response = client.post(reverse("dashboard:quote_form", args=[enquiry.reference]),
                           form_data(enquiry, event_day))
    assert response.status_code in (302, 403)
    assert not enquiry.quotes.exists()


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_customer_sees_and_accepts_the_quote(client, customer, quoted, lang):
    client.force_login(customer)
    page = client.get(url("account:request_detail", quoted.reference, lang=lang)).text
    assert ("৳24,000" in page) or ("৳২৪,০০০" in page)
    assert url("account:quote_accept", quoted.reference, lang=lang) in page
    response = client.post(url("account:quote_accept", quoted.reference, lang=lang),
                           {"revision": "1"})
    assert response.status_code == 302
    quoted.refresh_from_db()
    assert quoted.status == S.ACCEPTED


def test_other_customer_cannot_see_or_answer_a_quote(client, other_customer, quoted):
    client.force_login(other_customer)
    assert client.get(url("account:request_detail", quoted.reference)).status_code == 404
    assert client.post(url("account:quote_accept", quoted.reference),
                       {"revision": "1"}).status_code == 404
    assert client.post(url("account:quote_changes", quoted.reference),
                       {"revision": "1"}).status_code == 404


def test_customer_email_links_use_the_customers_language(enquiry, manager, site_content,
                                                         event_day):
    """Mimy may work in Bangla; an English-speaking customer still gets an /en/ link."""
    with translation.override("bn"):
        issue_quote(reference=enquiry.reference, staff=manager,
                    data=quote_input(site_content, event_day))
    email = OutboxMessage.objects.get(event_key=f"quote:{enquiry.pk}:1")
    assert email.context["action_url"].startswith("/en/account/")
