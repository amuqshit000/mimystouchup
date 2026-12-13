"""Phase 12: the acceptance checks from SYSTEM_DESIGN_DIAGRAMS.md section 13, end to end.

Checks already proven elsewhere are listed in ACCEPTANCE.md with the test that proves them;
this module adds the end-to-end ones that cut across apps.
"""

import uuid

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import translation

from apps.billing.models import Invoice
from apps.conftest import PASSWORD
from apps.core.models import Business
from apps.core.tests.test_accessibility import booked  # noqa: F401 (fixture)
from apps.ferry.models import FerryOrder
from apps.ferry.orders import place_order
from apps.ferry.tests.test_cart import add_saree, shop  # noqa: F401 (fixture)
from apps.payments.models import Allocation
from apps.payments.services import (
    VerifyResult,
    advance_fulfilment,
    record_cash,
    verify_payment,
)
from apps.payments.tests.test_payments import DETAILS, make_order, pay
from apps.workflow.models import RequestStatus

pytestmark = pytest.mark.django_db


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


# --- Retry order placement and payment verification: one order, one invoice, one allocation ---

def test_retried_checkout_and_verification_count_once(client, shop, customer,  # noqa: F811
                                                       manager):
    Business.objects.filter(slug="ferry").update(checkout_enabled=True, cod_advance_percent=30)
    client.force_login(customer)
    add_saree(client, shop)
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    key = uuid.uuid4()
    first, created = place_order(user=customer, details=DETAILS, payment_method="cod",
                                 submission_key=key, language="en")
    again, created_again = place_order(user=customer, details=DETAILS, payment_method="cod",
                                       submission_key=key, language="en")
    assert (created, created_again, first.pk) == (True, False, again.pk)
    assert FerryOrder.objects.count() == 1 and Invoice.objects.count() == 1
    payment = pay(first.ferryorder, customer)
    results = [verify_payment(payment_id=payment.pk, staff=manager) for _ in range(3)]
    assert results[0] == VerifyResult.VERIFIED
    assert all(r == VerifyResult.ALREADY_VERIFIED for r in results[1:])
    assert Allocation.objects.count() == 1


# --- COD advance verified and parcel delivered: balance outstanding until reconciled ---------

def test_cod_balance_stays_outstanding_until_reconciled(client, shop, customer,  # noqa: F811
                                                        manager):
    order = make_order(client, shop, customer, "cod")  # ৳4,920: ৳1,560 now, ৳3,360 on delivery
    ref = order.request.reference
    verify_payment(payment_id=pay(order, customer).pk, staff=manager)
    for step, extra in (("packed", {}), ("dispatched", {"carrier": "Steadfast"}),
                        ("delivered", {})):
        advance_fulfilment(reference=ref, staff=manager, step=step, **extra)
    order.refresh_from_db()
    assert order.fulfilment_status == FerryOrder.Fulfilment.DELIVERED
    assert order.payment_status != FerryOrder.PaymentStatus.PAID
    assert order.outstanding_paisa == 336_000
    assert order.request.status == RequestStatus.CONFIRMED  # not completed yet
    cash = record_cash(reference=ref, staff=manager, amount_paisa=336_000, courier="Steadfast")
    order.refresh_from_db()
    assert order.outstanding_paisa == 336_000  # recorded, not yet reconciled
    verify_payment(payment_id=cash.pk, staff=manager)
    order.refresh_from_db()
    order.request.refresh_from_db()
    assert order.outstanding_paisa == 0
    assert order.payment_status == FerryOrder.PaymentStatus.PAID
    assert order.request.status == RequestStatus.COMPLETED


# --- Customer guesses another account's URLs: denied at every private entry point -----------

def test_every_private_entry_point_refuses_another_customer(client, shop,  # noqa: F811
                                                             customer, other_customer,
                                                             booked):  # noqa: F811
    beauty, _quoted, beauty_invoice = booked
    ferry = make_order(Client(), shop, customer, "cod")
    ferry_invoice = ferry.current_invoice
    targets = [(beauty.reference, beauty_invoice.reference),
               (ferry.request.reference, ferry_invoice.reference)]
    client.force_login(other_customer)
    for ref, invoice in targets:
        for lang in ("en", "bn"):
            for name, args in (("account:request_detail", [ref]), ("account:thread", [ref]),
                               ("account:thread_poll", [ref]),
                               ("account:invoice_detail", [invoice]),
                               ("ferry:share", [ref])):
                response = client.get(url(name, *args, lang=lang))
                assert response.status_code in (302, 403, 404), (name, ref, lang)
                # A 404 page may echo the URL; it must not show the owner's details.
                assert customer.get_full_name() not in response.text, (name, ref, lang)
        for name in ("account:quote_accept", "account:quote_changes", "account:payment_submit",
                     "account:review_submit", "account:request_cancel", "account:thread"):
            response = client.post(url(name, ref), {"revision": 1, "body": "hello",
                                                     "rating": 5, "trx_id": "9BC4D7EF2A"})
            assert response.status_code in (302, 403, 404), (name, ref)
    for name, args in (("dashboard:request_detail", [beauty.reference]),
                       ("dashboard:invoice_detail", [beauty_invoice.reference]),
                       ("dashboard:reports", []), ("dashboard:expenses", []),
                       ("dashboard:payments", [])):
        assert client.get(reverse(name, args=args)).status_code == 403
    # Nothing changed for the owner.
    beauty.refresh_from_db()
    assert beauty.status == RequestStatus.CONFIRMED
    assert ferry.payments.count() == 0
    assert ferry.request.thread.messages.filter(body="hello").count() == 0


# --- Locale switches during sign-in and checkout: draft, brand, language and totals hold ----

def test_language_switch_and_sign_in_keep_the_checkout_right(client, shop,  # noqa: F811
                                                             customer):
    Business.objects.filter(slug="ferry").update(checkout_enabled=True, cod_advance_percent=30)
    add_saree(client, shop)  # as a guest, in English
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    client.get(f"/lang/bn/?next={url('ferry:cart')}")
    response = client.get(url("ferry:checkout", lang="bn"))
    assert response.status_code == 302 and "/bn/auth/login/" in response["Location"]
    client.post(url("account_login", lang="bn"), {"login": customer.email,
                                                  "password": PASSWORD})
    page = client.post(url("ferry:checkout", lang="bn"), {
        "recipient_name": "Rumana", "recipient_phone": "01712345678",
        "address": "House 12, Road 3, Ganginarpar", "district": "Mymensingh",
        "payment_method": "cod",
        "accept_policies": "on"})
    assert page.status_code == 302, page.context["form"].errors
    review = client.get(url("ferry:checkout_review", lang="bn"))
    assert review.status_code == 200
    assert 'lang="bn"' in review.text and 'data-brand="ferry"' in review.text
    assert "৳৪,৯২০" in review.text and "৳১,৫৬০" in review.text  # same totals, Bangla digits
    ctx = review.context
    client.post(url("ferry:checkout_review", lang="bn"), {
        "signature": str(ctx["signature"]), "submission_key": ctx["submission_key"],
        "discount": ctx["discount_paisa"]})
    order = FerryOrder.objects.get()
    assert (order.total_paisa, order.upfront_paisa, order.request.language) == (492_000, 156_000,
                                                                               "bn")
