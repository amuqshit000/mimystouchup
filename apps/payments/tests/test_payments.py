"""Phase 9: bKash submissions and verification, cash on delivery, refunds and fulfilment."""

import threading
import uuid

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import translation

from apps.audit.models import AuditEvent
from apps.billing.models import Invoice
from apps.core.models import Business
from apps.ferry.models import FerryOrder
from apps.ferry.orders import DeliveryDetails, cancel_order, place_order
from apps.ferry.tests.test_cart import add_saree, shop  # noqa: F401 (fixture)
from apps.notifications.models import OutboxMessage
from apps.payments.models import Allocation, Obligation, Payment, Refund
from apps.payments.services import (
    PaymentError,
    VerifyResult,
    advance_fulfilment,
    record_cash,
    record_refund,
    reject_payment,
    submit_bkash,
    verify_payment,
)
from apps.workflow.models import RequestStatus

pytestmark = pytest.mark.django_db

DETAILS = DeliveryDetails(recipient_name="Rumana", recipient_phone="+8801712345678",
                          address="House 12, Road 3, Ganginarpar", district="Mymensingh")


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


def make_order(client, shop, customer, method="cod"):  # noqa: F811
    Business.objects.filter(slug="ferry").update(checkout_enabled=True, cod_advance_percent=30)
    client.force_login(customer)
    add_saree(client, shop)  # ৳4,800
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})  # ৳120
    request, _ = place_order(user=customer, details=DETAILS, payment_method=method,
                             submission_key=uuid.uuid4(), language="en")
    return request.ferryorder


@pytest.fixture
def cod_order(client, shop, customer):  # noqa: F811
    return make_order(client, shop, customer, "cod")


def upfront(order):
    return order.obligations.get(kind="upfront", status="open")


def pay(order, customer, trx="9BC4D7EF2A", amount=None):
    obligation = upfront(order)
    return submit_bkash(reference=order.request.reference, customer=customer,
                        obligation_id=obligation.pk, trx_id=trx,
                        amount_paisa=amount or obligation.amount_paisa)


def test_order_creates_what_is_owed(cod_order):
    owed = {o.kind: (o.method, o.amount_paisa) for o in cod_order.obligations.all()}
    # 30% of ৳4,800 = ৳1,440 + ৳120 delivery upfront; ৳3,360 cash on delivery.
    assert owed == {"upfront": ("bkash", 156_000), "cod": ("cash", 336_000)}


def test_customer_submits_a_transaction_id(cod_order, customer, manager, client):
    page = client.get(url("account:request_detail", cod_order.request.reference)).text
    assert "Test mode: these bKash details are made up" in page
    assert "Send Money to send ৳1,560" in page
    response = client.post(url("account:payment_submit", cod_order.request.reference), {
        "obligation": upfront(cod_order).pk, "trx_id": " 9bc4-d7ef2a ", "amount": 1560,
        "sender_number": "01811 223344"})
    assert response.status_code == 302 and response["Location"].endswith("#payments")
    payment = Payment.objects.get()
    assert (payment.reference, payment.status, payment.amount_paisa) == ("9BC4D7EF2A",
                                                                         "pending", 156_000)
    assert payment.sender_number == "01811223344"
    cod_order.refresh_from_db()
    assert cod_order.payment_status == "awaiting" and cod_order.verified_paisa == 0
    assert OutboxMessage.objects.filter(event_key=f"staff-payment:{payment.pk}").exists()
    # Same ID again (double click): still one payment.
    client.post(url("account:payment_submit", cod_order.request.reference), {
        "obligation": upfront(cod_order).pk, "trx_id": "9BC4D7EF2A", "amount": 1560})
    assert Payment.objects.count() == 1


@pytest.mark.parametrize("trx", ["123", "ABC DEF GHI JKL MNO", "<script>", ""])
def test_transaction_ids_are_checked(cod_order, customer, client, trx):
    response = client.post(url("account:payment_submit", cod_order.request.reference), {
        "obligation": upfront(cod_order).pk, "trx_id": trx, "amount": 1560})
    assert response.status_code == 400 and not Payment.objects.exists()


def test_a_transaction_id_counts_once_across_orders(client, shop, customer, other_customer):  # noqa: F811
    first = make_order(client, shop, customer)
    second = make_order(client, shop, other_customer)
    pay(first, customer)
    with pytest.raises(PaymentError):
        pay(second, other_customer)


def test_customers_cannot_pay_into_someone_elses_order(cod_order, other_customer, client):
    client.force_login(other_customer)
    response = client.post(url("account:payment_submit", cod_order.request.reference), {
        "obligation": upfront(cod_order).pk, "trx_id": "9BC4D7EF2A", "amount": 1560})
    assert response.status_code == 404 and not Payment.objects.exists()


def test_verify_counts_once_and_updates_the_invoice(cod_order, customer, manager):
    payment = pay(cod_order, customer)
    assert verify_payment(payment_id=payment.pk, staff=manager) == VerifyResult.VERIFIED
    assert verify_payment(payment_id=payment.pk, staff=manager) == \
        VerifyResult.ALREADY_VERIFIED
    assert Allocation.objects.count() == 1
    cod_order.refresh_from_db()
    assert cod_order.payment_status == "advance" and cod_order.verified_paisa == 156_000
    assert upfront_status(cod_order) == "paid"
    invoice = Invoice.objects.get()
    assert (invoice.verified_paisa, invoice.balance_due_paisa) == (156_000, 336_000)
    assert OutboxMessage.objects.filter(event_key=f"payment-verified:{payment.pk}").count() == 1
    assert AuditEvent.objects.filter(action="payment.verified").count() == 1


def upfront_status(order):
    return order.obligations.get(kind="upfront").status


def test_rejected_ids_can_be_corrected(cod_order, customer, manager):
    wrong = pay(cod_order, customer, trx="AAAAAAAAAA")
    assert reject_payment(payment_id=wrong.pk, staff=manager, reason="No such payment")
    assert not reject_payment(payment_id=wrong.pk, staff=manager, reason="again")
    assert verify_payment(payment_id=wrong.pk, staff=manager) == VerifyResult.REJECTED_BEFORE
    fixed = pay(cod_order, customer, trx="BBBBBBBBBB")
    assert fixed.replaces == wrong
    assert verify_payment(payment_id=fixed.pk, staff=manager) == VerifyResult.VERIFIED
    cod_order.refresh_from_db()
    assert cod_order.verified_paisa == 156_000


@pytest.mark.django_db(transaction=True)
def test_simultaneous_verification_counts_once(client, shop, customer, manager):  # noqa: F811
    order = make_order(client, shop, customer)
    payment = pay(order, customer)
    barrier, results = threading.Barrier(2), []

    def verify():
        try:
            barrier.wait()
            results.append(verify_payment(payment_id=payment.pk, staff=manager))
        finally:
            connection.close()

    threads = [threading.Thread(target=verify) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r.value for r in results) == ["already", "verified"]
    assert Allocation.objects.count() == 1


def test_work_starts_only_after_the_advance_is_verified(cod_order, customer, manager):
    ref = cod_order.request.reference
    with pytest.raises(PaymentError):
        advance_fulfilment(reference=ref, staff=manager, step="packed")
    verify_payment(payment_id=pay(cod_order, customer).pk, staff=manager)
    advance_fulfilment(reference=ref, staff=manager, step="packed")
    with pytest.raises(PaymentError):  # the courier is required
        advance_fulfilment(reference=ref, staff=manager, step="dispatched")
    advance_fulfilment(reference=ref, staff=manager, step="dispatched", carrier="Steadfast",
                       tracking_number="SF123")
    email = OutboxMessage.objects.get(event_key=f"order-dispatched:{cod_order.pk}")
    assert email.context["cod_due_paisa"] == 336_000
    advance_fulfilment(reference=ref, staff=manager, step="delivered")
    cod_order.refresh_from_db()
    assert cod_order.status == "placed"  # cash not reconciled yet
    cash = record_cash(reference=ref, staff=manager, amount_paisa=336_000, courier="Steadfast")
    with pytest.raises(PaymentError):
        record_cash(reference=ref, staff=manager, amount_paisa=336_000)
    cod_order.refresh_from_db()
    assert cod_order.payment_status == "advance"  # recorded, not yet received
    assert verify_payment(payment_id=cash.pk, staff=manager) == VerifyResult.VERIFIED
    cod_order.refresh_from_db()
    assert (cod_order.payment_status, cod_order.status) == ("paid", "completed")
    assert cod_order.request.status == RequestStatus.COMPLETED


def test_bkash_balance_must_be_paid_before_dispatch(client, shop, customer, manager):  # noqa: F811
    order = make_order(client, shop, customer, "bkash")
    ref = order.request.reference
    assert [o.kind for o in order.obligations.all()] == ["upfront"]
    FerryOrder.objects.filter(pk=order.pk).update(upfront_paisa=200_000, balance_paisa=292_000,
                                                  balance_due="dispatch")
    order.refresh_from_db()
    # Simulate a custom quote with a 40% advance by rebuilding what is owed.
    from apps.payments.services import build_obligations

    order.obligations.all().delete()
    build_obligations(order)
    verify_payment(payment_id=pay(order, customer).pk, staff=manager)
    advance_fulfilment(reference=ref, staff=manager, step="packed")
    with pytest.raises(PaymentError, match="before dispatch"):
        advance_fulfilment(reference=ref, staff=manager, step="dispatched", carrier="Pathao")
    balance = order.obligations.get(kind="balance", status="open")
    second = submit_bkash(reference=ref, customer=customer, obligation_id=balance.pk,
                          trx_id="CCCCCCCCCC", amount_paisa=292_000)
    verify_payment(payment_id=second.pk, staff=manager)
    advance_fulfilment(reference=ref, staff=manager, step="dispatched", carrier="Pathao")
    order.refresh_from_db()
    assert order.payment_status == "paid" and order.fulfilment_status == "dispatched"


def test_cancelled_orders_are_refunded_up_to_what_was_paid(cod_order, customer, manager):
    verify_payment(payment_id=pay(cod_order, customer).pk, staff=manager)
    ref = cod_order.request.reference
    with pytest.raises(PaymentError):  # nothing to refund while the order stands
        record_refund(reference=ref, staff=manager, amount_paisa=1000, method="bkash")
    assert cancel_order(reference=ref, staff=manager, reason="Out of stock")
    assert not Obligation.objects.filter(status="open").exists()
    assert "will be refunded" in cod_order.request.thread.messages.last().body
    with pytest.raises(PaymentError):
        record_refund(reference=ref, staff=manager, amount_paisa=156_100, method="bkash")
    record_refund(reference=ref, staff=manager, amount_paisa=156_000, method="bkash",
                  refund_ref="RF12345678")
    assert Refund.objects.get().amount_paisa == 156_000


def test_paying_more_counts_towards_the_balance_then_is_refundable(cod_order, customer,
                                                                    manager):
    payment = pay(cod_order, customer, amount=200_000)
    verify_payment(payment_id=payment.pk, staff=manager)
    cod_order.refresh_from_db()
    assert cod_order.verified_paisa == 200_000  # ৳440 extra went to the cash balance
    assert cod_order.obligations.get(kind="cod").remaining_paisa == 336_000 - 44_000
    with pytest.raises(PaymentError):  # the cash balance isn't paid by bKash on the website
        submit_bkash(reference=cod_order.request.reference, customer=customer,
                     obligation_id=cod_order.obligations.get(kind="cod").pk,
                     trx_id="DDDDDDDDDD", amount_paisa=400_000)
    big = Payment.objects.create(order=cod_order, method="bkash", reference="EEEEEEEEEE",
                                 amount_paisa=400_000, submitted_by=customer)
    verify_payment(payment_id=big.pk, staff=manager)
    assert "more than was due" in cod_order.request.thread.messages.last().body
    record_refund(reference=cod_order.request.reference, staff=manager,
                  amount_paisa=108_000, method="bkash")
    with pytest.raises(PaymentError):
        record_refund(reference=cod_order.request.reference, staff=manager, amount_paisa=100,
                      method="bkash")


def test_staff_pages(cod_order, customer, manager, client):
    payment = pay(cod_order, customer)
    client.force_login(manager)
    listing = client.get(reverse("dashboard:payments")).text
    assert "9BC4D7EF2A" in listing and cod_order.request.reference in listing
    client.post(reverse("dashboard:payment_action", args=[payment.pk]),
                {"action": "verify", "next": "payments"})
    payment.refresh_from_db()
    assert payment.status == "verified" and payment.reviewed_by == manager
    detail = client.get(reverse("dashboard:request_detail",
                                args=[cod_order.request.reference])).text
    assert "Mark as: Packed" in detail and "Mark as: Being made" in detail
    client.post(reverse("dashboard:order_action", args=[cod_order.request.reference]),
                {"action": "fulfil", "step": "packed"})
    cod_order.refresh_from_db()
    assert cod_order.fulfilment_status == "packed"


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_payment_pages_pass_the_accessibility_audit(cod_order, customer, manager, client,
                                                    lang):
    from apps.core.tests.test_accessibility import audit

    pay(cod_order, customer)
    ref = cod_order.request.reference
    pages = {"order": client.get(url("account:request_detail", ref, lang=lang)).text,
             "pay errors": client.post(url("account:payment_submit", ref, lang=lang), {
                 "obligation": upfront(cod_order).pk, "trx_id": "x", "amount": ""}).text}
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    pages["payments"] = client.get(reverse("dashboard:payments")).text
    pages["staff order"] = client.get(reverse("dashboard:request_detail", args=[ref])).text
    assert {name: audit(html) for name, html in pages.items() if audit(html)} == {}
