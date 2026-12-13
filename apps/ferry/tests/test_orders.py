"""Phase 8: checkout, custom quotes with measurements, orders, agreed changes, cancellation."""

import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.billing.models import Invoice, LineKind, Quote
from apps.billing.quotes import (
    AcceptResult,
    LineInput,
    QuoteError,
    QuoteInput,
    accept_quote,
    issue_quote,
    request_changes,
)
from apps.conftest import image_upload
from apps.core.models import Business
from apps.ferry.models import Cart, FerryOrder, Measurement
from apps.ferry.orders import (
    DeliveryDetails,
    OrderError,
    cancel_order,
    payment_plan,
    place_order,
)
from apps.ferry.requests import share_summary
from apps.ferry.tests.test_cart import add, add_saree, shop, url  # noqa: F401 (fixture)
from apps.notifications.models import OutboxMessage
from apps.workflow.models import Photo, RequestStatus, WorkRequest

pytestmark = pytest.mark.django_db

ADDRESS = {"recipient_name": "Rumana Akter", "recipient_phone": "01712345678",
           "address": "House 12, Road 3, Ganginarpar", "district": "Mymensingh",
           "delivery_notes": "Call after 5pm"}


@pytest.fixture
def open_shop(shop):  # noqa: F811 (pytest fixture argument)
    Business.objects.filter(slug="ferry").update(
        checkout_enabled=True, cod_advance_percent=30,
        policies_en="Exchanges within 3 days.", policies_bn="৩ দিনের মধ্যে বদল।")
    return shop


@pytest.fixture
def saree_cart(client, open_shop, customer):
    """Signed-in customer with one priced saree (৳4,800) and Dhaka delivery (৳120)."""
    client.force_login(customer)
    add_saree(client, open_shop)
    client.post(url("ferry:cart_update"), {"zone": open_shop["dhaka"].pk})
    return client


def checkout(client, method="cod", **overrides):
    data = {**ADDRESS, "payment_method": method, "accept_policies": "on", **overrides}
    return client.post(url("ferry:checkout"), data)


def review_page(client):
    page = client.get(url("ferry:checkout_review"))
    ctx = page.context
    return page, {"signature": str(ctx["signature"]), "submission_key": ctx["submission_key"]}


# --- payment plan ------------------------------------------------------------------------------

def test_cod_plan_matches_the_owners_example():
    plan = payment_plan(items_paisa=200_000, discount_paisa=0, delivery_fee_paisa=12_000,
                        method="cod", advance_percent=30)
    assert (plan.upfront_paisa, plan.balance_paisa, plan.total_paisa) == (72_000, 140_000,
                                                                           212_000)
    assert plan.balance_due == FerryOrder.BalanceDue.ON_DELIVERY


def test_cod_advance_is_on_the_discounted_price_and_rounds_up_to_a_taka():
    # ৳1,650 - ৳25 discount = ৳1,625 × 25% = ৳406.25 -> ৳407, plus ৳60 delivery
    plan = payment_plan(items_paisa=165_000, discount_paisa=2_500, delivery_fee_paisa=6_000,
                        method="cod", advance_percent=25)
    assert plan.upfront_paisa == 46_700
    assert plan.upfront_paisa + plan.balance_paisa == plan.total_paisa == 168_500


def test_bkash_plans_full_or_with_an_advance():
    full = payment_plan(items_paisa=480_000, discount_paisa=0, delivery_fee_paisa=12_000,
                        method="bkash", advance_percent=None)
    assert (full.upfront_paisa, full.balance_paisa) == (492_000, 0)
    assert full.balance_due == FerryOrder.BalanceDue.NONE
    deposit = payment_plan(items_paisa=2_000_000, discount_paisa=0, delivery_fee_paisa=12_000,
                           method="bkash", advance_percent=40)
    assert (deposit.upfront_paisa, deposit.balance_paisa) == (812_000, 1_200_000)
    assert deposit.balance_due == FerryOrder.BalanceDue.BEFORE_DISPATCH


@pytest.mark.parametrize("percent", [None, 20, 51])
def test_cod_advance_must_be_25_to_50_percent(percent):
    with pytest.raises(OrderError):
        payment_plan(items_paisa=100_000, discount_paisa=0, delivery_fee_paisa=0,
                     method="cod", advance_percent=percent)


# --- website checkout ------------------------------------------------------------------------

def test_guests_sign_in_before_checkout_and_keep_their_cart(client, open_shop):
    add_saree(client, open_shop)
    response = client.get(url("ferry:checkout"))
    assert response.status_code == 302 and "/auth/login/" in response["Location"]
    assert Cart.objects.get().lines.count() == 1


def test_checkout_places_one_order_with_invoice_and_clears_the_cart(saree_cart, customer):
    assert checkout(saree_cart).status_code == 302
    page, data = review_page(saree_cart)
    assert "৳1,560" in page.text  # 30% of ৳4,800 = ৳1,440 + ৳120 delivery
    response = saree_cart.post(url("ferry:checkout_review"), data)
    request = WorkRequest.objects.get()
    assert response["Location"].endswith(f"/account/requests/{request.reference}/#payments")
    assert request.status == RequestStatus.CONFIRMED
    order = request.ferryorder
    assert (order.payment_method, order.advance_percent) == ("cod", 30)
    assert (order.total_paisa, order.upfront_paisa, order.balance_paisa) == (492_000, 156_000,
                                                                             336_000)
    assert order.payment_status == "awaiting" and order.fulfilment_status == "waiting"
    assert order.recipient_phone == "+8801712345678"
    invoice = Invoice.objects.get()
    assert invoice.reference.startswith("INV-FR-") and invoice.order == order
    assert invoice.quote is None and invoice.total_paisa == order.total_paisa
    assert "৳1,560 upfront by bKash" in invoice.payment_terms_en
    assert [line.kind for line in invoice.lines.all()] == [LineKind.GARMENT, LineKind.DELIVERY]
    assert not Cart.objects.get(user=customer).lines.exists()
    keys = set(OutboxMessage.objects.values_list("event_key", flat=True))
    assert f"invoice:{invoice.pk}" in keys
    assert AuditEvent.objects.filter(action="order.placed").count() == 1
    # A second click (same submission) goes to the same order: nothing new is created.
    again = saree_cart.post(url("ferry:checkout_review"), data)
    assert again["Location"].endswith("#order")
    assert WorkRequest.objects.count() == FerryOrder.objects.count() == Invoice.objects.count() == 1


def test_a_cart_changed_after_review_must_be_reviewed_again(saree_cart, open_shop):
    checkout(saree_cart)
    _page, data = review_page(saree_cart)
    add_saree(saree_cart, open_shop, value=open_shop["gold"])
    response = saree_cart.post(url("ferry:checkout_review"), data, follow=True)
    assert "Your cart changed since you reviewed it" in response.text
    assert not FerryOrder.objects.exists()


def test_checkout_form_errors(saree_cart):
    response = checkout(saree_cart, address="short", payment_method="", accept_policies="")
    assert response.status_code == 200
    errors = response.context["form"].errors
    assert set(errors) == {"address", "payment_method", "accept_policies"}


def test_made_to_measure_items_need_a_quote_not_checkout(saree_cart, open_shop):
    add(saree_cart, open_shop["lehenga"])
    cart = saree_cart.get(url("ferry:cart")).text
    assert url("ferry:quote_request") in cart and url("ferry:checkout") not in cart
    response = saree_cart.get(url("ferry:checkout"), follow=True)
    assert "Ask for a quote instead" in response.text


def test_checkout_is_off_until_the_owner_turns_it_on(saree_cart):
    Business.objects.filter(slug="ferry").update(checkout_enabled=False)
    assert url("ferry:checkout") not in saree_cart.get(url("ferry:cart")).text
    response = saree_cart.get(url("ferry:checkout"), follow=True)
    assert "Ordering on the website isn&#x27;t open yet" in response.text


def test_two_tabs_cannot_order_the_same_cart_twice(saree_cart, customer):
    details = DeliveryDetails(recipient_name="R", recipient_phone="+8801712345678",
                              address="House 12, Road 3", district="Mymensingh")
    place_order(user=customer, details=details, payment_method="bkash",
                submission_key=uuid.uuid4(), language="en")
    with pytest.raises(OrderError):
        place_order(user=customer, details=details, payment_method="bkash",
                    submission_key=uuid.uuid4(), language="en")
    assert FerryOrder.objects.count() == 1


# --- custom requests and quotes -----------------------------------------------------------

@pytest.fixture
def custom_request(client, open_shop, customer):
    client.force_login(customer)
    add(client, open_shop["lehenga"])
    client.post(url("ferry:cart_update"), {"zone": open_shop["dhaka"].pk})
    form = client.get(url("ferry:quote_request")).context["form"]
    bust = open_shop["lehenga"].measurement_fields.get()
    line_pk = form.priced.ok_lines[0].line.pk
    response = client.post(url("ferry:quote_request"), {
        "submission_key": str(uuid.uuid4()), "notes": "Red silk for a December wedding",
        f"m_{line_pk}_{bust.pk}": "34.5", "photos": [image_upload()]})
    assert response.status_code == 302
    return WorkRequest.objects.get()


def ferry_quote(request, manager, *, method="cod", percent=30, price=2_000_000, delivery=12_000,
                key=None, discount=0):
    lines = [LineInput(kind=LineKind.GARMENT, description_en="Lehenga (Fabric: Silk)",
                       description_bn="লেহেঙ্গা", quantity=1, unit_price_paisa=price)]
    if delivery:
        lines.append(LineInput(kind=LineKind.DELIVERY, description_en="Delivery",
                               description_bn="ডেলিভারি", quantity=1,
                               unit_price_paisa=delivery))
    return issue_quote(reference=request.reference, staff=manager, data=QuoteInput(
        lines=lines, valid_until=timezone.now() + timedelta(days=5),
        submission_key=key or uuid.uuid4(), discount_paisa=discount, payment_method=method,
        advance_percent=percent, lead_time="3 weeks after the advance"))


def test_quote_request_keeps_measurements_and_photos_private(custom_request, customer, client):
    detail = custom_request.ferryrequest
    assert detail.channel == "website" and detail.notes == "Red silk for a December wedding"
    measurement = Measurement.objects.get()
    assert (measurement.label_en, str(measurement.value), measurement.unit) == ("Bust", "34.5",
                                                                               "in")
    assert Photo.objects.get().purpose == "reference"
    assert not Cart.objects.get(user=customer).lines.exists()
    summary = share_summary(detail, "en")
    assert "34.5" not in summary and "Bust" not in summary and "December" not in summary
    page = client.get(url("account:request_detail", custom_request.reference)).text
    assert "Your measurements" in page and "34.5" in page


def test_accepting_a_custom_quote_places_the_order(custom_request, manager, customer, client):
    quote = ferry_quote(custom_request, manager)
    page = client.get(url("account:request_detail", custom_request.reference)).text
    assert "Accept and place order" in page and "Where should we deliver?" in page
    # The address is required: without it nothing is accepted.
    bad = client.post(url("account:quote_accept", custom_request.reference),
                      {"revision": quote.revision})
    assert bad.status_code == 400 and not FerryOrder.objects.exists()
    response = client.post(url("account:quote_accept", custom_request.reference),
                           {"revision": quote.revision, **ADDRESS})
    assert response["Location"].endswith("#order")
    custom_request.refresh_from_db()
    assert custom_request.status == RequestStatus.CONFIRMED
    order = custom_request.ferryorder
    assert order.quote == quote and order.lead_time == "3 weeks after the advance"
    # 30% of ৳20,000 = ৳6,000 + ৳120 delivery upfront; ৳14,000 on delivery.
    assert (order.upfront_paisa, order.balance_paisa) == (612_000, 1_400_000)
    invoice = order.current_invoice
    assert invoice.quote == quote and invoice.total_paisa == 2_012_000
    events = list(custom_request.events.values_list("to_status", flat=True))
    assert events[-2:] == ["accepted", "confirmed"]
    again = accept_quote(reference=custom_request.reference, customer=customer,
                         revision=quote.revision, details=None)
    assert again == AcceptResult.ALREADY_ACCEPTED
    assert Invoice.objects.count() == 1


def test_ferry_quote_rejects_a_cod_advance_outside_the_rule(custom_request, manager):
    with pytest.raises(QuoteError):
        ferry_quote(custom_request, manager, method="cod", percent=60)
    quote = ferry_quote(custom_request, manager)
    with pytest.raises(IntegrityError), transaction.atomic():
        Quote.objects.filter(pk=quote.pk).update(advance_percent=10)


def test_staff_quote_form_prefills_from_the_request(custom_request, manager, client):
    client.force_login(manager)
    path = reverse("dashboard:quote_form", args=[custom_request.reference])
    page = client.get(path)
    form = page.context["form"]
    assert form.initial["delivery_fee"] == 120 and form.initial["payment_method"] == "cod"
    assert "Bust" in page.text and "34.5" in page.text
    response = client.post(path, {
        "submission_key": str(uuid.uuid4()), "item_qty_0": 1, "item_price_0": 19500,
        "delivery_fee": 100, "discount": 0, "payment_method": "cod", "advance_percent": 60,
        "valid_until": (timezone.localdate() + timedelta(days=3)).isoformat()})
    assert response.status_code == 200
    assert "advance_percent" in response.context["form"].errors
    response = client.post(path, {
        "submission_key": str(uuid.uuid4()), "item_qty_0": 1, "item_price_0": 19500,
        "delivery_fee": 100, "discount": 500, "payment_method": "bkash", "advance_percent": 100,
        "lead_time": "3 weeks", "valid_until": (timezone.localdate()
                                               + timedelta(days=3)).isoformat()})
    assert response.status_code == 302
    quote = Quote.objects.get()
    assert (quote.payment_method, quote.advance_percent) == ("bkash", None)
    assert quote.total_paisa == 1_950_000 + 10_000 - 50_000
    assert quote.ferry_plan.balance_paisa == 0


# --- agreed changes (amendments) -------------------------------------------------------------

@pytest.fixture
def placed(custom_request, manager, customer):
    quote = ferry_quote(custom_request, manager)
    accept_quote(reference=custom_request.reference, customer=customer,
                 revision=quote.revision, details=DeliveryDetails.from_cleaned(
                     {**ADDRESS, "recipient_phone": "+8801712345678"}))
    custom_request.refresh_from_db()
    return custom_request


def test_a_change_needs_the_customers_acceptance(placed, manager, customer, client):
    order = placed.ferryorder
    first_invoice = order.current_invoice
    change = ferry_quote(placed, manager, price=2_200_000, delivery=0, method="cod", percent=50)
    placed.refresh_from_db()
    assert placed.status == RequestStatus.CONFIRMED  # still an order while the change waits
    statuses = dict(Quote.objects.values_list("revision", "status"))
    assert statuses == {1: "accepted", 2: "sent"}
    order.refresh_from_db()
    assert order.total_paisa == 2_012_000  # unchanged until accepted
    page = client.get(url("account:request_detail", placed.reference)).text
    assert "Proposed change to your order" in page and "Accept the change" in page
    assert accept_quote(reference=placed.reference, customer=customer,
                        revision=change.revision) == AcceptResult.ACCEPTED
    order.refresh_from_db()
    assert (order.total_paisa, order.upfront_paisa, order.delivery_fee_paisa) == (
        2_200_000, 1_100_000, 0)
    first_invoice.refresh_from_db()
    assert first_invoice.status == Invoice.Status.VOID
    amended = order.current_invoice
    assert amended.amends == first_invoice and amended.total_paisa == 2_200_000
    assert dict(Quote.objects.values_list("revision", "status")) == {1: "superseded",
                                                                       2: "accepted"}
    assert AuditEvent.objects.filter(action="order.amended").count() == 1


def test_asking_for_changes_to_a_change_keeps_the_order(placed, manager, customer):
    change = ferry_quote(placed, manager, price=2_100_000)
    assert request_changes(reference=placed.reference, customer=customer,
                           revision=change.revision, message="Can it be ready sooner?")
    placed.refresh_from_db()
    assert placed.status == RequestStatus.CONFIRMED
    assert placed.ferryorder.total_paisa == 2_012_000
    assert dict(Quote.objects.values_list("revision", "status")) == {1: "accepted", 2: "changes"}


def test_a_replaced_proposal_cannot_be_accepted(placed, manager, customer):
    old = ferry_quote(placed, manager, price=2_100_000)
    ferry_quote(placed, manager, price=2_050_000)
    assert accept_quote(reference=placed.reference, customer=customer,
                        revision=old.revision) == AcceptResult.NOT_CURRENT
    assert placed.ferryorder.total_paisa == 2_012_000


def test_dispatched_orders_cannot_be_changed(placed, manager):
    FerryOrder.objects.filter(pk=placed.pk).update(fulfilment_status="dispatched")
    with pytest.raises(QuoteError):
        ferry_quote(placed, manager, price=2_100_000)


# --- cancellation and privacy ---------------------------------------------------------------

def test_staff_cancel_voids_the_invoice_and_emails_once(placed, manager, client):
    client.force_login(manager)
    path = reverse("dashboard:order_action", args=[placed.reference])
    client.post(path, {"action": "cancel", "reason": "Fabric unavailable"})
    client.post(path, {"action": "cancel", "reason": "again"})
    placed.refresh_from_db()
    assert placed.status == RequestStatus.CANCELLED
    order = placed.ferryorder
    assert order.status == "cancelled" and order.cancel_reason == "Fabric unavailable"
    assert not order.invoices.filter(status="issued").exists()
    assert OutboxMessage.objects.filter(event_key=f"request-status:{placed.pk}:cancelled",
                                        template="request_status").count() == 1
    assert not cancel_order(reference=placed.reference, staff=manager)


def test_orders_and_invoices_are_private(placed, other_customer, client):
    client.force_login(other_customer)
    invoice = placed.ferryorder.current_invoice
    assert client.get(url("account:request_detail", placed.reference)).status_code == 404
    assert client.get(url("account:invoice_detail", invoice.reference)).status_code == 404
    assert accept_quote(reference=placed.reference, customer=other_customer,
                        revision=1) == AcceptResult.NOT_FOUND


def test_staff_orders_list_and_invoice(placed, manager, client):
    client.force_login(manager)
    listing = client.get(reverse("dashboard:orders")).text
    assert placed.reference in listing and "Rumana Akter" in listing
    assert "No orders here yet." in client.get(reverse("dashboard:orders"),
                                               {"show": "cancelled"}).text
    found = client.get(reverse("dashboard:orders"), {"show": "all", "q": "01712"}).text
    assert placed.reference in found
    invoice = placed.ferryorder.current_invoice
    page = client.get(reverse("dashboard:invoice_detail", args=[invoice.reference])).text
    assert "Order reference" in page and "Ganginarpar" in page and "Cash on delivery" in page


def test_bangla_order_pages_use_bangla_digits(placed, client, customer):
    client.force_login(customer)
    page = client.get(url("account:request_detail", placed.reference, lang="bn")).text
    assert "৳৬,১২০" in page  # upfront ৳6,120


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_phase8_pages_pass_the_accessibility_audit(saree_cart, open_shop, manager, client,
                                                   customer, lang):
    from apps.core.tests.test_accessibility import audit

    pages = {"checkout": saree_cart.get(url("ferry:checkout", lang=lang)).text,
             "checkout errors": saree_cart.post(url("ferry:checkout", lang=lang), {}).text,
             "policies": saree_cart.get(url("ferry:policies", lang=lang)).text}
    checkout(saree_cart)
    pages["review"] = saree_cart.get(url("ferry:checkout_review", lang=lang)).text
    _page, data = review_page(saree_cart)
    saree_cart.post(url("ferry:checkout_review"), data)
    ref = WorkRequest.objects.get().reference
    pages["order"] = saree_cart.get(url("account:request_detail", ref, lang=lang)).text
    invoice = Invoice.objects.get()
    pages["invoice"] = saree_cart.get(url("account:invoice_detail", invoice.reference,
                                          lang=lang)).text
    add(saree_cart, open_shop["lehenga"])
    pages["quote request"] = saree_cart.get(url("ferry:quote_request", lang=lang)).text
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    pages["staff order"] = client.get(reverse("dashboard:request_detail", args=[ref])).text
    pages["staff change form"] = client.get(reverse("dashboard:quote_form", args=[ref])).text
    pages["orders"] = client.get(reverse("dashboard:orders")).text
    assert {name: audit(html) for name, html in pages.items() if audit(html)} == {}
