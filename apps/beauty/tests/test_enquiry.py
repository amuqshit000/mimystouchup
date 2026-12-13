import io
import uuid
from datetime import datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone, translation
from PIL import Image

from apps.beauty.models import BeautyEnquiry, Reservation, ServiceRequestLine, TravelArea
from apps.conftest import image_upload
from apps.jobs.models import Job
from apps.notifications.models import OutboxMessage
from apps.workflow.models import Message, Photo, RequestStatus, Thread, WorkRequest

pytestmark = pytest.mark.django_db


def url(name="beauty:enquiry", *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


def form_data(site_content, today, **overrides):
    data = {
        "submission_key": str(uuid.uuid4()),
        "event_date": (today + timedelta(days=20)).isoformat(),
        "preferred_start": "15:00",
        "ready_by": "18:00",
        "location": "studio",
        "contact_phone": "01712345678",
        "notes": "Red and gold lehenga",
        f"service_{site_content['service'].pk}": "2",
        f"service_{site_content['studio_only'].pk}": "0",
    }
    data.update(overrides)
    return data


def submit(client, data, files=None):
    payload = dict(data)
    if files:
        payload["photos"] = files
    return client.post(url(), payload)


# --- the page ---------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["en", "bn"])
def test_guest_can_open_the_form(client, site_content, lang):
    response = client.get(url(lang=lang))
    assert response.status_code == 200
    assert "Bridal makeup" in response.text or "ব্রাইডাল মেকআপ" in response.text
    assert "Hidden" not in response.text  # unpublished services are not offered


def test_calendar_date_and_service_prefill(client, site_content, today):
    day = today + timedelta(days=10)
    response = client.get(url() + f"?date={day.isoformat()}&service=bridal-makeup")
    assert f'value="{day.isoformat()}"' in response.text
    assert f'name="service_{site_content["service"].pk}" value="1"' in response.text


# --- guest drafts -------------------------------------------------------------------------------

def test_guest_post_keeps_draft_and_asks_to_sign_in(client, site_content, today, customer):
    data = form_data(site_content, today, notes="Keep me please")
    response = submit(client, data)
    assert response.status_code == 302
    login = url("account_login")
    assert response["Location"].startswith(login) and "restore" in response["Location"]
    assert WorkRequest.objects.count() == 0

    client.force_login(customer)  # sign in (session key rotates, data stays)
    page = client.get(url() + "?restore=1")
    assert "Keep me please" in page.text
    assert data["submission_key"] in page.text  # same key: resubmits are still idempotent
    assert "We kept the details you entered" in page.text

    client.post(url(), data)
    assert WorkRequest.objects.count() == 1
    assert "Keep me please" not in client.get(url()).text  # draft cleared after sending


def test_draft_survives_language_switch(client, site_content, today, customer):
    submit(client, form_data(site_content, today, notes="Bangla please"))
    client.force_login(customer)
    assert "Bangla please" in client.get(url(lang="bn")).text


# --- submitting -------------------------------------------------------------------------------

def test_submit_creates_everything_once(client, site_content, today, customer, manager):
    client.force_login(customer)
    data = form_data(site_content, today)
    response = submit(client, data)
    request = WorkRequest.objects.get()
    assert response.status_code == 302 and response["Location"] == request.get_absolute_url()
    assert request.customer == customer and request.status == RequestStatus.RECEIVED
    assert request.business.slug == "touchup" and request.kind == "beauty"

    enquiry = BeautyEnquiry.objects.get(request=request)
    assert enquiry.preferred_start == time(15, 0) and enquiry.ready_by == time(18, 0)
    assert enquiry.contact_phone == "+8801712345678" and enquiry.artist is not None
    line = ServiceRequestLine.objects.get(enquiry=enquiry)
    assert line.client_count == 2 and line.starting_price_paisa == 1_200_000
    assert line.service_name_bn == "ব্রাইডাল মেকআপ"

    thread = Thread.objects.get(request=request)
    assert thread.messages.filter(sender=Message.Sender.SYSTEM).count() == 1
    templates = set(OutboxMessage.objects.values_list("template", "recipient_email"))
    assert ("enquiry_received", customer.email) in templates
    assert ("staff_new_request", manager.email) in templates

    # Double click / retry with the same form: still one request, one set of emails.
    submit(client, data)
    assert WorkRequest.objects.count() == 1
    assert OutboxMessage.objects.count() == 2


def test_submission_language_is_recorded(client, site_content, today, customer):
    client.force_login(customer)
    with translation.override("bn"):
        client.post(reverse("beauty:enquiry"), form_data(site_content, today))
    request = WorkRequest.objects.get()
    assert request.language == "bn"
    assert "ধন্যবাদ" in request.thread.messages.first().body


@pytest.mark.parametrize(("overrides", "field_error"), [
    ({"service_X": "0"}, "Choose at least one service"),
    ({"event_date": "2020-01-01"}, "from tomorrow onwards"),
    ({"ready_by": "14:00"}, "after the start time"),
    ({"alternate_start": "10:00"}, "Add the alternate date"),
    ({"location": "travel"}, "Choose the area"),
])
def test_validation_errors(client, site_content, today, customer, overrides, field_error):
    client.force_login(customer)
    data = form_data(site_content, today)
    if "service_X" in overrides:
        data[f"service_{site_content['service'].pk}"] = "0"
        overrides = {}
    data.update(overrides)
    response = submit(client, data)
    assert response.status_code == 200
    assert field_error in response.text
    assert WorkRequest.objects.count() == 0


def test_fully_blocked_date_is_refused(client, site_content, today, customer, artist):
    day = today + timedelta(days=12)
    tz = timezone.get_default_timezone()
    Reservation.objects.create(
        artist=artist, kind="block",
        during=(timezone.make_aware(datetime.combine(day, time.min), tz),
                timezone.make_aware(datetime.combine(day + timedelta(days=1), time.min), tz)))
    client.force_login(customer)
    response = submit(client, form_data(site_content, today, event_date=day.isoformat()))
    assert "isn&#x27;t available on this date" in response.text
    assert WorkRequest.objects.count() == 0


def test_travel_needs_venue_and_travel_services(client, site_content, today, customer):
    client.force_login(customer)
    area = TravelArea.objects.get()
    data = form_data(site_content, today, location="travel", travel_area=str(area.pk),
                     venue_address="House 5, Road 2", venue_name="Hall")
    data[f"service_{site_content['studio_only'].pk}"] = "1"
    response = submit(client, data)
    assert "only available in the studio" in response.text
    data[f"service_{site_content['studio_only'].pk}"] = "0"
    submit(client, data)
    enquiry = BeautyEnquiry.objects.get()
    assert enquiry.location == "travel" and enquiry.travel_area == area
    assert enquiry.venue_address == "House 5, Road 2"


def test_studio_enquiry_drops_stray_venue_fields(client, site_content, today, customer):
    client.force_login(customer)
    submit(client, form_data(site_content, today, venue_address="Should be ignored"))
    assert BeautyEnquiry.objects.get().venue_address == ""


# --- photos -------------------------------------------------------------------------------------

def test_inspiration_photos_are_sanitised_and_queued(client, site_content, today, customer):
    client.force_login(customer)
    submit(client, form_data(site_content, today),
           files=[image_upload("a.jpg"), image_upload("b.png", fmt="PNG", mode="RGBA")])
    photos = list(Photo.objects.order_by("pk"))
    assert len(photos) == 2 and all(p.status == Photo.Status.PENDING for p in photos)
    assert {p.purpose for p in photos} == {"inspiration"}
    assert photos[0].extension == "jpg" and photos[1].extension == "png"
    stored = photos[0].file.open("rb").read()
    assert b"SecretCameraMaker" not in stored
    assert not Image.open(io.BytesIO(stored)).getexif()
    assert photos[0].uuid.hex in photos[0].file.name  # random name, not the user's filename
    assert Job.objects.filter(kind="moderate_photo").count() == 2


@pytest.mark.parametrize("bad", [
    lambda: __import__("django.core.files.uploadedfile", fromlist=["x"]).SimpleUploadedFile(
        "evil.jpg", b"<?php echo 'hi'; ?>", content_type="image/jpeg"),
    lambda: image_upload("anim.gif", fmt="GIF"),
    lambda: image_upload("tiny.jpg", size=(20, 20)),
])
def test_unsafe_or_unsupported_uploads_are_rejected(client, site_content, today, customer, bad):
    client.force_login(customer)
    response = submit(client, form_data(site_content, today), files=[bad()])
    assert response.status_code == 200
    assert WorkRequest.objects.count() == 0 and Photo.objects.count() == 0


def test_too_many_photos(client, site_content, today, customer):
    client.force_login(customer)
    response = submit(client, form_data(site_content, today),
                      files=[image_upload(f"{i}.jpg") for i in range(5)])
    assert "up to 4 photos" in response.text
    assert WorkRequest.objects.count() == 0


def test_oversized_photo(client, site_content, today, customer, settings):
    settings.PHOTO_MAX_BYTES = 1000
    client.force_login(customer)
    response = submit(client, form_data(site_content, today), files=[image_upload()])
    assert "8 MB or smaller" in response.text


# --- customer pages -----------------------------------------------------------------------------

def _enquiry(client, site_content, today, user):
    client.force_login(user)
    submit(client, form_data(site_content, today))
    client.logout()
    return WorkRequest.objects.filter(customer=user).latest("pk")


def test_customer_sees_only_own_requests(client, site_content, today, customer,
                                         other_customer):
    mine = _enquiry(client, site_content, today, customer)
    theirs = _enquiry(client, site_content, today, other_customer)
    client.force_login(customer)
    listing = client.get(url("account:enquiries")).text
    assert mine.reference in listing and theirs.reference not in listing
    assert client.get(url("account:request_detail", mine.reference)).status_code == 200
    assert client.get(url("account:request_detail", theirs.reference)).status_code == 404
    assert client.post(url("account:request_cancel", theirs.reference)).status_code == 404
    theirs.refresh_from_db()
    assert theirs.status == RequestStatus.RECEIVED


def test_customer_can_cancel_before_confirmation(client, site_content, today, customer):
    request = _enquiry(client, site_content, today, customer)
    client.force_login(customer)
    client.post(url("account:request_cancel", request.reference))
    request.refresh_from_db()
    assert request.status == RequestStatus.CANCELLED
    assert OutboxMessage.objects.filter(template="request_status",
                                        recipient_email=customer.email).count() == 1
    # A second click changes nothing and sends nothing.
    client.post(url("account:request_cancel", request.reference))
    assert OutboxMessage.objects.filter(template="request_status").count() == 1


def test_request_detail_shows_awaiting_artist_label(client, site_content, today, customer):
    request = _enquiry(client, site_content, today, customer)
    WorkRequest.objects.filter(pk=request.pk).update(status=RequestStatus.ACCEPTED)
    client.force_login(customer)
    page = client.get(url("account:request_detail", request.reference)).text
    assert "Awaiting artist confirmation" in page
    assert "Chat about your enquiry" in page
