from datetime import datetime, time, timedelta

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone, translation

from apps.beauty import availability
from apps.beauty.models import Artist, Reservation


def local(day, hour, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)),
                               timezone.get_default_timezone())


def reserve(artist, start, end, **extra):
    return Reservation.objects.create(artist=artist, kind=extra.pop("kind", "block"),
                                      during=(start, end), **extra)


@pytest.mark.django_db
def test_overlapping_reservations_are_rejected_by_the_database(artist, today):
    day = today + timedelta(days=5)
    reserve(artist, local(day, 10), local(day, 14))
    with pytest.raises(IntegrityError), transaction.atomic():
        reserve(artist, local(day, 13), local(day, 16), kind="appointment")


@pytest.mark.django_db
def test_adjacent_reservations_may_touch(artist, today):
    day = today + timedelta(days=5)
    reserve(artist, local(day, 10), local(day, 14))
    reserve(artist, local(day, 14), local(day, 16))
    assert Reservation.objects.count() == 2


@pytest.mark.django_db
def test_cancelled_reservations_do_not_block(artist, today):
    day = today + timedelta(days=5)
    reserve(artist, local(day, 10), local(day, 14), is_active=False)
    reserve(artist, local(day, 11), local(day, 12))


@pytest.mark.django_db
def test_different_artists_do_not_conflict(artist, today):
    other = Artist.objects.create(display_name="Assistant")
    day = today + timedelta(days=5)
    reserve(artist, local(day, 10), local(day, 14))
    reserve(other, local(day, 10), local(day, 14))


@pytest.mark.django_db
def test_empty_or_inverted_ranges_are_rejected(artist, today):
    day = today + timedelta(days=5)
    with pytest.raises(IntegrityError), transaction.atomic():
        reserve(artist, local(day, 10), local(day, 10))


@pytest.mark.django_db
def test_day_statuses(artist, today):
    full, partial, free = (today + timedelta(days=n) for n in (3, 4, 5))
    reserve(artist, local(full, 0), local(full + timedelta(days=1), 0))
    reserve(artist, local(partial, 14), local(partial, 18))
    statuses = availability.day_statuses(artist, today, today + timedelta(days=6), today)
    assert statuses[today] == availability.PAST
    assert statuses[full] == availability.UNAVAILABLE
    assert statuses[partial] == availability.LIMITED
    assert statuses[free] == availability.AVAILABLE


@pytest.mark.django_db
def test_two_blocks_covering_a_day_make_it_unavailable(artist, today):
    day = today + timedelta(days=3)
    reserve(artist, local(day, 0), local(day, 12))
    reserve(artist, local(day, 12), local(day + timedelta(days=1), 0))
    statuses = availability.day_statuses(artist, day, day + timedelta(days=1), today)
    assert statuses[day] == availability.UNAVAILABLE


@pytest.mark.django_db
def test_public_calendar_never_shows_private_details(client, site_content, artist, today):
    day = today + timedelta(days=3)
    reserve(artist, local(day, 9), local(day, 11), private_note="Secret client Rahima")
    with translation.override("en"):
        url = reverse("beauty:availability")
    response = client.get(url, {"month": day.strftime("%Y-%m")})
    assert response.status_code == 200
    assert "Rahima" not in response.text
    assert "09:00" not in response.text and "9 a.m." not in response.text
    assert "Some times taken" in response.text


@pytest.mark.django_db
def test_calendar_month_is_clamped_to_booking_horizon(client, site_content):
    with translation.override("en"):
        url = reverse("beauty:availability")
    assert client.get(url, {"month": "1999-01"}).status_code == 200
    assert client.get(url, {"month": "not-a-month"}).status_code == 200
