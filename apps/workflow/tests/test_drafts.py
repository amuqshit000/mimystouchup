import pytest
from django.http import QueryDict
from django.test import RequestFactory

from apps.workflow.drafts import (
    clear_draft,
    draft_to_initial,
    load_draft,
    querydict_to_draft,
    save_draft,
)


class FakeSession(dict):
    modified = False


def make_request():
    request = RequestFactory().get("/")
    request.session = FakeSession()
    return request


def test_round_trip_keeps_multi_values():
    request = make_request()
    data = querydict_to_draft(QueryDict("a=1&b=x&b=y&csrfmiddlewaretoken=t"))
    save_draft(request, "enquiry", data)
    loaded = load_draft(request, "enquiry")
    assert loaded == {"a": ["1"], "b": ["x", "y"]}
    assert draft_to_initial(loaded) == {"a": "1", "b": ["x", "y"]}
    clear_draft(request, "enquiry")
    assert load_draft(request, "enquiry") is None


def test_oversized_draft_is_not_saved():
    request = make_request()
    save_draft(request, "enquiry", {"x": "y" * 50_000})
    assert load_draft(request, "enquiry") is None


@pytest.mark.django_db
def test_session_draft_survives_login(client, customer):
    from django.contrib.auth import login  # noqa: F401  (documented behaviour under test)

    session = client.session
    session["workflow_drafts"] = {"enquiry": {"saved_at": 9e12, "data": {"notes": ["Hi"]}}}
    session.save()
    old_key = client.session.session_key
    client.force_login(customer)
    assert client.session.session_key != old_key  # rotated for security
    assert client.session["workflow_drafts"]["enquiry"]["data"] == {"notes": ["Hi"]}
