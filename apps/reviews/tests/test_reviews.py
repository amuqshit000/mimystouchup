"""Phase 11: reviews of completed bookings and orders, moderated before publishing."""

import pytest
from django.urls import reverse
from django.utils import translation

from apps.audit.models import AuditEvent
from apps.core.tests.test_accessibility import booked  # noqa: F401 (fixture)
from apps.notifications.models import OutboxMessage
from apps.reviews.models import Review
from apps.reviews.services import ReviewError, moderate, public_name, submit_review
from apps.workflow.models import RequestStatus, WorkRequest

pytestmark = pytest.mark.django_db


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


@pytest.fixture
def completed(booked):  # noqa: F811
    request, _other, _invoice = booked
    WorkRequest.objects.filter(pk=request.pk).update(status=RequestStatus.COMPLETED)
    request.refresh_from_db()
    return request


def write(client, request, rating=5, body="Beautiful work, very calm and on time."):
    return client.post(url("account:review_submit", request.reference),
                       {"rating": rating, "body": body})


def test_only_completed_requests_can_be_reviewed(client, customer, booked):  # noqa: F811
    request, _other, _invoice = booked
    client.force_login(customer)
    assert "How was your booking?" not in client.get(request.get_absolute_url()).text
    write(client, request)
    assert not Review.objects.exists()


def test_customer_reviews_and_mimy_is_told(client, customer, manager, completed):
    client.force_login(customer)
    page = client.get(completed.get_absolute_url()).text
    assert "How was your booking?" in page
    response = write(client, completed, rating=4)
    assert response.status_code == 302
    review = Review.objects.get()
    assert (review.rating, review.status, review.business.slug) == (4, "pending", "touchup")
    assert review.display_name == public_name(customer)
    email = OutboxMessage.objects.get(event_key__startswith="review:", recipient=manager)
    assert email.context["event"] == "review" and email.context["rating"] == 4
    page = client.get(completed.get_absolute_url()).text
    assert "Waiting for approval" in page


def test_nothing_is_public_until_published(client, customer, manager, completed):
    submit_review(reference=completed.reference, user=customer, rating=5,
                  body="Lovely bridal look!", language="en")
    review = Review.objects.get()
    assert "Lovely bridal look!" not in client.get(url("core:home")).text
    moderate(review_id=review.pk, staff=manager, publish=True, reply="Thank you!")
    home = client.get(url("core:home")).text
    assert "Lovely bridal look!" in home and "Thank you!" in home
    assert "5.0 out of 5 from 1 review" in home
    assert "Lovely bridal look!" not in client.get(url("ferry:landing")).text
    assert AuditEvent.objects.filter(action="review.moderated").exists()


def test_an_edit_goes_back_to_mimy(client, customer, manager, completed):
    client.force_login(customer)
    write(client, completed)
    review = Review.objects.get()
    moderate(review_id=review.pk, staff=manager, publish=True)
    write(client, completed, rating=3, body="Good, but started late.")
    review.refresh_from_db()
    assert (review.status, review.rating, review.revision) == ("pending", 3, 2)
    assert "started late" not in client.get(url("core:home")).text
    assert OutboxMessage.objects.filter(event_key__startswith="review:").count() == 2
    write(client, completed, rating=3, body="Good, but started late.")  # double submit
    review.refresh_from_db()
    assert review.revision == 2


def test_customers_cannot_review_someone_elses_request(client, other_customer, completed):
    client.force_login(other_customer)
    assert write(client, completed).status_code == 404
    with pytest.raises(ReviewError):
        submit_review(reference=completed.reference, user=other_customer, rating=5,
                      body="Not mine at all", language="en")


@pytest.mark.parametrize("data", [{"rating": 6, "body": "Great work overall."},
                                  {"rating": 5, "body": "ok"}, {"body": "No rating given"}])
def test_review_form_is_validated(client, customer, completed, data):
    client.force_login(customer)
    response = client.post(url("account:review_submit", completed.reference), data)
    assert response.status_code == 400
    assert not Review.objects.exists()


def test_staff_review_page_and_hiding(client, customer, manager, completed):
    submit_review(reference=completed.reference, user=customer, rating=2,
                  body="Not what I expected.", language="en")
    review = Review.objects.get()
    client.force_login(manager)
    page = client.get(reverse("dashboard:reviews")).text
    assert "Not what I expected." in page
    response = client.post(reverse("dashboard:review_action", args=[review.pk]), {
        "action": "reject", "note": "Discussed by phone", "next": "https://evil.example/"})
    assert response["Location"] == reverse("dashboard:reviews")
    review.refresh_from_db()
    assert (review.status, review.staff_note) == ("rejected", "Discussed by phone")
    client.force_login(customer)
    page = client.get(completed.get_absolute_url()).text
    assert "Discussed by phone" not in page and "Not published" in page


def test_customers_cannot_moderate(client, customer, completed):
    submit_review(reference=completed.reference, user=customer, rating=5,
                  body="Publishing my own review", language="en")
    client.force_login(customer)
    review = Review.objects.get()
    assert client.post(reverse("dashboard:review_action", args=[review.pk]),
                       {"action": "publish"}).status_code == 403
    assert client.get(reverse("dashboard:reviews")).status_code == 403


@pytest.mark.parametrize("name, shown", [("Nusrat Jahan Mim", "Nusrat M."), ("Rumana", "Rumana"),
                                         ("", "")])
def test_public_names_keep_surnames_private(customer, name, shown):
    customer.full_name = name
    assert public_name(customer) == shown
