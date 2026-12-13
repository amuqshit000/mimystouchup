import uuid
from datetime import datetime, time, timedelta

import pytest
from django.utils import timezone
from phonenumber_field.phonenumber import PhoneNumber

from apps.beauty.enquiries import submit_enquiry
from apps.billing.models import LineKind
from apps.billing.quotes import LineInput, QuoteInput, issue_quote


def local(day, hour, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)),
                               timezone.get_default_timezone())


def make_enquiry(customer, site_content, day, *, location="studio", language="en"):
    from apps.beauty.models import TravelArea

    data = {
        "submission_key": uuid.uuid4(), "event_date": day, "preferred_start": time(10, 0),
        "location": location, "contact_phone": PhoneNumber.from_string("+8801712345678"),
        "lines": [(site_content["service"], 2)], "notes": "",
    }
    if location == "travel":
        data.update(travel_area=TravelArea.objects.first(), venue_name="Hall",
                    venue_address="Road 1, Nakla")
    request, _ = submit_enquiry(customer=customer, data=data, language=language)
    return request


def quote_input(site_content, day, *, start=(10, 0), end=(12, 0), before=0, after=0,
                price=1_200_000, travel=0, discount=0, valid_days=5, key=None):
    lines = [LineInput(kind=LineKind.SERVICE, service=site_content["service"],
                       description_en="Bridal makeup", description_bn="ব্রাইডাল মেকআপ",
                       quantity=2, unit_price_paisa=price)]
    if travel:
        lines.append(LineInput(kind=LineKind.TRAVEL, description_en="Travel", quantity=1,
                               unit_price_paisa=travel))
    return QuoteInput(
        lines=lines, valid_until=timezone.now() + timedelta(days=valid_days),
        submission_key=key or uuid.uuid4(), discount_paisa=discount,
        starts_at=local(day, *start), ends_at=local(day, *end),
        travel_before_minutes=before, travel_after_minutes=after)


@pytest.fixture
def event_day(today):
    return today + timedelta(days=20)


@pytest.fixture
def enquiry(customer, site_content, event_day):
    return make_enquiry(customer, site_content, event_day)


@pytest.fixture
def quoted(enquiry, manager, site_content, event_day):
    issue_quote(reference=enquiry.reference, staff=manager,
                data=quote_input(site_content, event_day))
    enquiry.refresh_from_db()
    return enquiry
