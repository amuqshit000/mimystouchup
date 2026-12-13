import uuid

import pytest
from django.db import transaction

from apps.core.models import Business
from apps.workflow.models import RequestEvent, RequestStatus, Thread, WorkRequest
from apps.workflow.services import (
    InvalidTransition,
    create_request,
    lock_request,
    next_reference,
    requests_visible_to,
    transition,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def touchup(db):
    return Business.objects.create(slug="touchup", name_en="Mimy's Touchup")


def make(customer, business, key=None):
    return create_request(kind="beauty", business=business, customer=customer,
                          submission_key=key or uuid.uuid4(), language="en",
                          build_detail=lambda r: None)


def test_create_request_builds_thread_and_event(customer, touchup):
    request, created = make(customer, touchup)
    assert created
    assert request.reference.startswith("MT-") and request.reference.endswith("-00001")
    assert Thread.objects.filter(request=request).exists()
    assert RequestEvent.objects.get(request=request).to_status == RequestStatus.RECEIVED


def test_same_submission_key_is_idempotent(customer, touchup):
    key = uuid.uuid4()
    first, created1 = make(customer, touchup, key)
    second, created2 = make(customer, touchup, key)
    assert created1 and not created2 and first.pk == second.pk
    assert WorkRequest.objects.count() == 1


def test_failure_in_detail_rolls_everything_back(customer, touchup):
    def broken(request):
        raise ValueError("bad detail")

    with pytest.raises(ValueError):
        create_request(kind="beauty", business=touchup, customer=customer,
                       submission_key=uuid.uuid4(), language="en", build_detail=broken)
    assert WorkRequest.objects.count() == 0 and Thread.objects.count() == 0


def test_references_are_sequential_per_prefix(db):
    with transaction.atomic():
        a, b = next_reference("MT"), next_reference("MT")
        c = next_reference("FR")
    assert a.endswith("00001") and b.endswith("00002") and c.endswith("00001")


def test_valid_and_invalid_transitions(customer, touchup):
    request, _ = make(customer, touchup)
    with transaction.atomic():
        r = lock_request(pk=request.pk)
        transition(r, RequestStatus.DISCUSSING, actor=customer)
    request.refresh_from_db()
    assert request.status == RequestStatus.DISCUSSING
    with pytest.raises(InvalidTransition), transaction.atomic():
        transition(lock_request(pk=request.pk), RequestStatus.COMPLETED)
    assert RequestEvent.objects.filter(request=request).count() == 2


@pytest.mark.django_db(transaction=True)
def test_transition_requires_transaction(customer, touchup):
    request, _ = make(customer, touchup)
    with pytest.raises(RuntimeError):
        transition(request, RequestStatus.DISCUSSING)


def test_terminal_states_are_final(customer, touchup):
    request, _ = make(customer, touchup)
    with transaction.atomic():
        transition(lock_request(pk=request.pk), RequestStatus.DECLINED)
    for status in RequestStatus.values:
        with pytest.raises(InvalidTransition), transaction.atomic():
            transition(lock_request(pk=request.pk), status)


def test_visibility_rule(customer, other_customer, manager, touchup):
    mine, _ = make(customer, touchup)
    theirs, _ = make(other_customer, touchup)
    assert list(requests_visible_to(customer)) == [mine]
    assert set(requests_visible_to(manager)) == {mine, theirs}
