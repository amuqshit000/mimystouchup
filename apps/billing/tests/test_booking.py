import threading
from datetime import timedelta

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone, translation

from apps.audit.models import AuditEvent
from apps.beauty import availability
from apps.beauty.booking import (
    BookingConflict,
    BookingError,
    add_block,
    cancel_appointment,
    complete_appointment,
    confirm_appointment,
    remove_block,
)
from apps.beauty.models import Appointment, Reservation, Service
from apps.billing.models import Invoice
from apps.billing.quotes import accept_quote, issue_quote
from apps.core.models import Business
from apps.notifications.models import OutboxMessage
from apps.notifications.outbox import render
from apps.workflow.models import RequestStatus

from .conftest import local, make_enquiry, quote_input

pytestmark = pytest.mark.django_db
S = RequestStatus


def accepted_request(customer, manager, site_content, day, **quote_kwargs):
    request = make_enquiry(customer, site_content, day)
    issue_quote(reference=request.reference, staff=manager,
                data=quote_input(site_content, day, **quote_kwargs))
    accept_quote(reference=request.reference, customer=customer, revision=1)
    request.refresh_from_db()
    return request


@pytest.fixture
def accepted(customer, manager, site_content, event_day):
    return accepted_request(customer, manager, site_content, event_day, before=60, after=30,
                            travel=150_000, discount=100_000)


# --- confirmation -----------------------------------------------------------------------------

def test_confirmation_reserves_time_issues_invoice_and_emails(accepted, manager, event_day):
    appointment = confirm_appointment(reference=accepted.reference, staff=manager)
    accepted.refresh_from_db()
    assert accepted.status == S.CONFIRMED
    assert appointment.starts_at == local(event_day, 10)
    # The calendar reservation includes the travel buffers.
    assert appointment.reservation.kind == Reservation.Kind.APPOINTMENT
    assert appointment.reservation.during.lower == local(event_day, 9)
    assert appointment.reservation.during.upper == local(event_day, 12, 30)
    invoice = Invoice.objects.get()
    assert invoice.reference.startswith("INV-MT-")
    assert invoice.appointment == appointment and invoice.quote == appointment.quote
    assert (invoice.subtotal_paisa, invoice.discount_paisa, invoice.total_paisa) == (
        2_550_000, 100_000, 2_450_000)
    assert [line.kind for line in invoice.lines.all()] == ["service", "travel"]
    assert invoice.balance_due_paisa == 2_450_000
    keys = set(OutboxMessage.objects.filter(recipient=accepted.customer)
               .values_list("event_key", flat=True))
    assert f"booking-confirmed:{appointment.pk}" in keys
    assert f"invoice-issued:{invoice.pk}" in keys
    assert AuditEvent.objects.filter(action="appointment.confirmed").count() == 1


def test_booking_and_invoice_emails_render_in_bangla(accepted, manager):
    accepted.customer.profile.preferred_language = "bn"
    accepted.customer.profile.save()
    confirm_appointment(reference=accepted.reference, staff=manager)
    for template in ("booking_confirmed", "invoice_issued"):
        email = OutboxMessage.objects.get(template=template)
        email.language = "bn"
        subject, text, html = render(email)
        assert accepted.reference in subject
        assert "{%" not in text and html


def test_repeat_confirmation_creates_nothing_new(accepted, manager):
    first = confirm_appointment(reference=accepted.reference, staff=manager)
    second = confirm_appointment(reference=accepted.reference, staff=manager)
    assert first.pk == second.pk
    assert Appointment.objects.count() == 1 and Invoice.objects.count() == 1
    assert Reservation.objects.filter(kind="appointment").count() == 1
    assert OutboxMessage.objects.filter(template="invoice_issued").count() == 1


def test_only_accepted_requests_can_be_confirmed(customer, manager, site_content, event_day):
    request = make_enquiry(customer, site_content, event_day)
    with pytest.raises(BookingError):
        confirm_appointment(reference=request.reference, staff=manager)
    issue_quote(reference=request.reference, staff=manager,
                data=quote_input(site_content, event_day))
    with pytest.raises(BookingError):
        confirm_appointment(reference=request.reference, staff=manager)
    assert not Appointment.objects.exists()


def test_a_revision_after_acceptance_needs_a_new_acceptance(accepted, manager, site_content,
                                                            event_day):
    issue_quote(reference=accepted.reference, staff=manager,
                data=quote_input(site_content, event_day, start=(14, 0), end=(16, 0)))
    with pytest.raises(BookingError):
        confirm_appointment(reference=accepted.reference, staff=manager)
    assert not Invoice.objects.exists()


def test_conflict_with_a_block_rolls_everything_back(accepted, manager, artist, event_day):
    add_block(artist=artist, start=local(event_day, 12), end=local(event_day, 13),
              note="Family", staff=manager)
    with pytest.raises(BookingConflict) as exc:
        confirm_appointment(reference=accepted.reference, staff=manager)
    assert exc.value.conflicts  # the travel buffer after the service overlaps the block
    accepted.refresh_from_db()
    assert accepted.status == S.ACCEPTED
    assert not Appointment.objects.exists() and not Invoice.objects.exists()
    assert not OutboxMessage.objects.filter(template="booking_confirmed").exists()


def test_bookings_may_touch_but_not_overlap(customer, other_customer, manager, site_content,
                                            event_day):
    first = accepted_request(customer, manager, site_content, event_day, after=30)
    confirm_appointment(reference=first.reference, staff=manager)  # 10:00-12:30 reserved
    touching = accepted_request(other_customer, manager, site_content, event_day,
                                start=(13, 0), end=(14, 0), before=30)
    confirm_appointment(reference=touching.reference, staff=manager)  # 12:30-14:00
    clash = accepted_request(other_customer, manager, site_content, event_day,
                             start=(13, 30), end=(15, 0))
    with pytest.raises(BookingConflict):
        confirm_appointment(reference=clash.reference, staff=manager)


@pytest.mark.django_db(transaction=True)
def test_simultaneous_confirmations_cannot_double_book(site_content, manager, today):
    from apps.conftest import make_user

    day = today + timedelta(days=25)
    a = accepted_request(make_user("a@example.test"), manager, site_content, day)
    b = accepted_request(make_user("b@example.test"), manager, site_content, day,
                         start=(11, 0), end=(13, 0))
    barrier = threading.Barrier(2)
    results = {}

    def confirm(reference):
        try:
            barrier.wait()
            confirm_appointment(reference=reference, staff=manager)
            results[reference] = "ok"
        except BookingConflict:
            results[reference] = "conflict"
        finally:
            connection.close()

    threads = [threading.Thread(target=confirm, args=(r.reference,)) for r in (a, b)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results.values()) == ["conflict", "ok"]
    assert Appointment.objects.count() == 1 and Invoice.objects.count() == 1
    # The losing request is untouched and can be retried with a new time.
    loser = a if results[a.reference] == "conflict" else b
    loser.refresh_from_db()
    assert loser.status == S.ACCEPTED


def test_confirmed_booking_shows_on_the_public_calendar_without_details(client, accepted,
                                                                        manager, artist,
                                                                        event_day):
    confirm_appointment(reference=accepted.reference, staff=manager)
    statuses = availability.day_statuses(artist, event_day, event_day + timedelta(days=1),
                                         timezone.localdate())
    assert statuses[event_day] == availability.LIMITED
    with translation.override("en"):
        page = client.get(reverse("beauty:availability"),
                          {"month": event_day.strftime("%Y-%m")}).text
    assert accepted.customer.get_full_name() not in page and accepted.reference not in page


# --- after confirmation -----------------------------------------------------------------------

def test_cancelling_frees_the_calendar_voids_the_invoice_and_emails_once(accepted, manager,
                                                                         artist, event_day):
    appointment = confirm_appointment(reference=accepted.reference, staff=manager)
    assert cancel_appointment(reference=accepted.reference, staff=manager, reason="Unwell")
    assert not cancel_appointment(reference=accepted.reference, staff=manager)
    appointment.refresh_from_db()
    accepted.refresh_from_db()
    assert appointment.status == Appointment.Status.CANCELLED
    assert accepted.status == S.CANCELLED
    assert not Reservation.objects.get(pk=appointment.reservation_id).is_active
    invoice = Invoice.objects.get()
    assert invoice.status == Invoice.Status.VOID and invoice.balance_due_paisa == 0
    assert OutboxMessage.objects.filter(template="appointment_cancelled").count() == 1
    statuses = availability.day_statuses(artist, event_day, event_day + timedelta(days=1),
                                         timezone.localdate())
    assert statuses[event_day] == availability.AVAILABLE


def test_completion_only_after_the_start(accepted, manager):
    appointment = confirm_appointment(reference=accepted.reference, staff=manager)
    assert not complete_appointment(reference=accepted.reference, staff=manager)
    Appointment.objects.filter(pk=appointment.pk).update(
        starts_at=timezone.now() - timedelta(hours=2), ends_at=timezone.now())
    assert complete_appointment(reference=accepted.reference, staff=manager)
    accepted.refresh_from_db()
    assert accepted.status == S.COMPLETED


def test_invoice_is_a_snapshot(accepted, manager, site_content):
    confirm_appointment(reference=accepted.reference, staff=manager)
    Service.objects.filter(pk=site_content["service"].pk).update(name_en="Renamed",
                                                                 starting_price_paisa=1)
    Business.objects.filter(slug="touchup").update(name_en="Changed name")
    invoice = Invoice.objects.get()
    assert invoice.business_name_en == "Mimy's Touchup"
    assert invoice.lines.first().description_en == "Bridal makeup"
    invoice.total_paisa = 1
    with pytest.raises(ValueError):
        invoice.save()


# --- invoice pages ------------------------------------------------------------------------------

def invoice_url(name, reference, lang="en"):
    with translation.override(lang):
        return reverse(name, args=[reference])


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_customer_views_own_invoice(client, accepted, manager, lang):
    confirm_appointment(reference=accepted.reference, staff=manager)
    invoice = Invoice.objects.get()
    client.force_login(accepted.customer)
    listing = client.get(_invoices_url(lang)).text
    assert invoice.reference in listing
    page = client.get(invoice_url("account:invoice_detail", invoice.reference, lang))
    assert page.status_code == 200
    assert ("৳24,500" in page.text) or ("৳২৪,৫০০" in page.text)
    assert "data-print" in page.text


def _invoices_url(lang):
    with translation.override(lang):
        return reverse("account:invoices")


def test_invoices_are_private(client, accepted, manager, other_customer):
    confirm_appointment(reference=accepted.reference, staff=manager)
    invoice = Invoice.objects.get()
    detail = invoice_url("account:invoice_detail", invoice.reference)
    assert client.get(detail).status_code == 302  # guests are sent to sign in
    client.force_login(other_customer)
    assert client.get(detail).status_code == 404
    assert invoice.reference not in client.get(_invoices_url("en")).text
    assert client.get(reverse("dashboard:invoice_detail",
                              args=[invoice.reference])).status_code in (302, 403)
    client.force_login(manager)
    assert client.get(reverse("dashboard:invoice_detail",
                              args=[invoice.reference])).status_code == 200


def test_customer_request_page_shows_booking_and_invoice(client, accepted, manager):
    confirm_appointment(reference=accepted.reference, staff=manager)
    client.force_login(accepted.customer)
    with translation.override("en"):
        page = client.get(accepted.get_absolute_url()).text
    assert "Your booking" in page and Invoice.objects.get().reference in page


# --- staff pages ------------------------------------------------------------------------------

def test_staff_confirms_from_the_request_page(client, accepted, manager):
    client.force_login(manager)
    page = client.get(reverse("dashboard:request_detail", args=[accepted.reference])).text
    assert "Confirm booking" in page
    response = client.post(reverse("dashboard:booking_action", args=[accepted.reference]),
                           {"action": "confirm"})
    assert response.status_code == 302
    accepted.refresh_from_db()
    assert accepted.status == S.CONFIRMED


def test_staff_page_warns_about_conflicts_before_confirming(client, accepted, manager, artist,
                                                           event_day):
    Reservation.objects.create(artist=artist, kind="block", private_note="Dentist",
                               during=(local(event_day, 11), local(event_day, 12)))
    client.force_login(manager)
    page = client.get(reverse("dashboard:request_detail", args=[accepted.reference])).text
    assert "overlaps your calendar" in page and "Dentist" in page
    client.post(reverse("dashboard:booking_action", args=[accepted.reference]),
                {"action": "confirm"})
    accepted.refresh_from_db()
    assert accepted.status == S.ACCEPTED


def test_customers_cannot_use_booking_actions(client, accepted):
    client.force_login(accepted.customer)
    response = client.post(reverse("dashboard:booking_action", args=[accepted.reference]),
                           {"action": "confirm"})
    assert response.status_code in (302, 403)
    assert not Appointment.objects.exists()


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_staff_calendar_shows_bookings_blocks_and_pending(client, accepted, manager, artist,
                                                          event_day, customer, site_content,
                                                          lang):
    confirm_appointment(reference=accepted.reference, staff=manager)
    other = make_enquiry(customer, site_content, event_day + timedelta(days=1))
    issue_quote(reference=other.reference, staff=manager,
                data=quote_input(site_content, event_day + timedelta(days=1)))
    add_block(artist=artist, start=local(event_day, 18), end=local(event_day, 20),
              note="Private dinner", staff=manager)
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    page = client.get(reverse("dashboard:calendar"), {"month": event_day.strftime("%Y-%m")})
    assert page.status_code == 200
    assert accepted.reference in page.text and other.reference in page.text
    assert "Private dinner" in page.text


def test_staff_adds_and_removes_blocks(client, manager, artist, event_day):
    client.force_login(manager)
    response = client.post(reverse("dashboard:calendar"), {
        "start_date": event_day.isoformat(), "all_day": "on", "note": "Holiday"})
    assert response.status_code == 302
    block = Reservation.objects.get(kind="block")
    assert block.during.lower == local(event_day, 0)
    assert block.during.upper == local(event_day + timedelta(days=1), 0)
    overlapping = client.post(reverse("dashboard:calendar"), {
        "start_date": event_day.isoformat(), "start_time": "10:00", "end_time": "11:00"})
    assert overlapping.status_code == 200
    assert "overlaps" in overlapping.text and Reservation.objects.count() == 1
    client.post(reverse("dashboard:remove_block", args=[block.pk]))
    block.refresh_from_db()
    assert not block.is_active
    assert AuditEvent.objects.filter(action__startswith="calendar.block").count() == 2
    assert remove_block(pk=block.pk) is False


def test_booking_reservations_cannot_be_edited_in_system_admin(client, accepted, manager):
    appointment = confirm_appointment(reference=accepted.reference, staff=manager)
    client.force_login(manager)
    url = reverse("admin:beauty_reservation_change", args=[appointment.reservation_id])
    response = client.post(url, {"is_active": ""})
    assert response.status_code in (302, 403)
    assert Reservation.objects.get(pk=appointment.reservation_id).is_active
