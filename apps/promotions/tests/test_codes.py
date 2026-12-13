"""Phase 11: discount codes at Ferry checkout."""

import threading
import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.test import Client
from django.urls import reverse
from django.utils import timezone, translation

from apps.audit.models import AuditEvent
from apps.billing.models import Invoice
from apps.conftest import make_user
from apps.core.models import Business
from apps.ferry.orders import CodeRejected, DeliveryDetails, cancel_order, place_order
from apps.ferry.tests.test_cart import add_saree, shop  # noqa: F401 (fixture)
from apps.promotions.models import DiscountCode, Redemption
from apps.promotions.services import DiscountError, discount_for, evaluate

pytestmark = pytest.mark.django_db

DETAILS = DeliveryDetails(recipient_name="Rumana", recipient_phone="+8801712345678",
                          address="House 12, Road 3, Ganginarpar", district="Mymensingh")
ADDRESS = {"recipient_name": "Rumana Akter", "recipient_phone": "01712345678",
           "address": "House 12, Road 3, Ganginarpar", "district": "Mymensingh"}


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


def make_code(manager, **fields):
    data = {"code": "EID10", "kind": "percent", "percent": 10, "created_by": manager}
    data.update(fields)
    return DiscountCode.objects.create(**data)


def fill_cart(client, shop, user):  # noqa: F811
    Business.objects.filter(slug="ferry").update(checkout_enabled=True, cod_advance_percent=30)
    client.force_login(user)
    add_saree(client, shop)  # ৳4,800
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})  # ৳120


def order_with(user, code="", key=None):
    request, _ = place_order(user=user, details=DETAILS, payment_method="cod",
                             submission_key=key or uuid.uuid4(), language="en",
                             discount_code=code)
    return request.ferryorder


# --- arithmetic --------------------------------------------------------------------------------

def test_percent_codes_round_down_to_a_taka_and_respect_the_cap(manager):
    code = make_code(manager, percent=15)
    assert discount_for(code, 333_350) == 50_000  # 15% of ৳3,333.50 = ৳500.02 -> ৳500
    code.max_discount_paisa = 30_000
    assert discount_for(code, 333_350) == 30_000


def test_amount_codes_never_exceed_the_items(manager):
    code = make_code(manager, code="FLAT500", kind="amount", percent=None, amount_paisa=50_000)
    assert discount_for(code, 480_000) == 50_000
    assert discount_for(code, 30_000) == 30_000


# --- checkout ------------------------------------------------------------------------------------

def test_checkout_applies_the_code_to_the_items_not_delivery(client, shop, customer,  # noqa: F811
                                                              manager):
    make_code(manager)
    fill_cart(client, shop, customer)
    response = client.post(url("ferry:checkout"), {
        **ADDRESS, "payment_method": "cod", "accept_policies": "on", "discount_code": " eid10 "})
    assert response.status_code == 302
    page = client.get(url("ferry:checkout_review"))
    assert "Discount (EID10)" in page.text and "−৳480" in page.text
    # ৳4,800 - ৳480 = ৳4,320; 30% = ৳1,296 + ৳120 delivery upfront
    assert "৳1,416" in page.text and "Place order · ৳4,440" in page.text
    ctx = page.context
    client.post(url("ferry:checkout_review"), {
        "signature": str(ctx["signature"]), "submission_key": ctx["submission_key"],
        "discount": ctx["discount_paisa"]})
    redemption = Redemption.objects.get()
    order = redemption.order
    assert (order.discount_paisa, order.total_paisa, order.upfront_paisa) == (48_000, 444_000,
                                                                              141_600)
    invoice = Invoice.objects.get(order=order)
    assert (invoice.discount_paisa, invoice.total_paisa) == (48_000, 444_000)
    assert AuditEvent.objects.get(action="order.placed").after["discount_code"] == "EID10"


def test_a_bad_code_is_explained_on_the_checkout_form(client, shop, customer):  # noqa: F811
    fill_cart(client, shop, customer)
    response = client.post(url("ferry:checkout"), {
        **ADDRESS, "payment_method": "cod", "accept_policies": "on", "discount_code": "NOPE"})
    assert response.status_code == 200
    assert "We couldn&#x27;t find that code" in response.text


def test_a_code_that_changes_after_review_sends_the_customer_back(client, shop,  # noqa: F811
                                                                   customer, manager):
    code = make_code(manager)
    fill_cart(client, shop, customer)
    client.post(url("ferry:checkout"), {**ADDRESS, "payment_method": "cod",
                                        "accept_policies": "on", "discount_code": "EID10"})
    ctx = client.get(url("ferry:checkout_review")).context
    code.percent = 20
    code.save()
    response = client.post(url("ferry:checkout_review"), {
        "signature": str(ctx["signature"]), "submission_key": ctx["submission_key"],
        "discount": ctx["discount_paisa"]})
    assert response["Location"].endswith(url("ferry:checkout_review"))
    assert not Redemption.objects.exists()
    code.is_active = False
    code.save()
    response = client.get(url("ferry:checkout_review"))
    assert response["Location"].endswith(url("ferry:checkout"))
    assert client.session["ferry_checkout"]["discount_code"] == ""


@pytest.mark.parametrize("change, message", [
    ({"is_active": False}, "isn't valid any more"),
    ({"ends_on": -1}, "has expired"),
    ({"starts_on": 1}, "can't be used yet"),
    ({"min_items_paisa": 500_000}, "at least ৳5,000"),
    ({"eligibility": "listed"}, "isn't available for your account"),
])
def test_eligibility_and_dates(shop, customer, manager, change, message):  # noqa: F811
    today = timezone.localdate()
    fields = {k: today + timedelta(days=v) if k.endswith("_on") else v
              for k, v in change.items()}
    make_code(manager, **fields)
    with pytest.raises(DiscountError, match=message):
        evaluate("EID10", user=customer, items_paisa=480_000)


def test_listed_customers_can_use_their_code(customer, manager):
    code = make_code(manager, eligibility="listed")
    code.customers.add(customer)
    assert evaluate("eid10", user=customer, items_paisa=480_000).discount_paisa == 48_000


def test_limits_per_customer_total_and_first_order(client, shop, customer,  # noqa: F811
                                                    other_customer, manager):
    make_code(manager, max_redemptions=2)
    fill_cart(client, shop, customer)
    order_with(customer, "EID10")
    fill_cart(client, shop, customer)
    with pytest.raises(CodeRejected, match="already used this code"):
        order_with(customer, "EID10")
    other = Client()
    fill_cart(other, shop, other_customer)
    order_with(other_customer, "EID10")
    third = make_user("third@example.com")
    with pytest.raises(DiscountError, match="fully used"):
        evaluate("EID10", user=third, items_paisa=480_000)
    make_code(manager, code="WELCOME", eligibility="first")
    with pytest.raises(DiscountError, match="first order only"):
        evaluate("WELCOME", user=customer, items_paisa=480_000)
    assert evaluate("WELCOME", user=third, items_paisa=480_000)


def test_a_cancelled_order_gives_the_use_back(client, shop, customer, manager):  # noqa: F811
    code = make_code(manager, max_redemptions=1)
    fill_cart(client, shop, customer)
    order = order_with(customer, "EID10")
    assert code.used_count == 1
    assert cancel_order(reference=order.request.reference, staff=manager)
    assert Redemption.objects.get().released_at is not None
    assert code.used_count == 0
    assert evaluate("EID10", user=customer, items_paisa=480_000)


def test_retrying_the_same_checkout_redeems_once(client, shop, customer, manager):  # noqa: F811
    make_code(manager)
    fill_cart(client, shop, customer)
    key = uuid.uuid4()
    order_with(customer, "EID10", key=key)
    order_with(customer, "EID10", key=key)
    assert Redemption.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_the_last_use_goes_to_one_customer_only(shop, customer, other_customer,  # noqa: F811
                                                 manager):
    make_code(manager, max_redemptions=1)
    for user in (customer, other_customer):
        fill_cart(Client(), shop, user)
    barrier, errors = threading.Barrier(2), []

    def buy(user):
        try:
            barrier.wait()
            order_with(user, "EID10")
        except CodeRejected as exc:
            errors.append(str(exc))
        finally:
            connection.close()

    threads = [threading.Thread(target=buy, args=(u,)) for u in (customer, other_customer)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert Redemption.objects.count() == 1
    assert len(errors) == 1 and "fully used" in errors[0]


# --- staff pages -------------------------------------------------------------------------------

def test_staff_create_and_edit_codes(client, manager, customer):
    client.force_login(manager)
    response = client.post(reverse("dashboard:promotion_new"), {
        "code": "vip-200", "kind": "amount", "amount_taka": "200", "eligibility": "listed",
        "customer_emails": customer.email, "max_per_customer": "1", "is_active": "on"})
    assert response.status_code == 302, response.context["form"].errors
    code = DiscountCode.objects.get()
    assert (code.code, code.amount_paisa, code.percent) == ("VIP-200", 20_000, None)
    assert list(code.customers.all()) == [customer]
    bad = client.post(reverse("dashboard:promotion_edit", args=[code.pk]), {
        "code": "VIP-200", "kind": "percent", "percent": "95", "eligibility": "everyone",
        "max_per_customer": "1"})
    assert bad.status_code == 200 and "from 1 to 90" in bad.text
    assert AuditEvent.objects.filter(action="discount.saved").count() == 1
    assert client.get(reverse("dashboard:promotions")).status_code == 200


def test_customers_cannot_manage_codes(client, customer):
    client.force_login(customer)
    assert client.get(reverse("dashboard:promotions")).status_code == 403
    assert client.post(reverse("dashboard:promotion_new"), {"code": "X"}).status_code == 403


def test_guessing_codes_is_rate_limited(client, shop, customer, settings):  # noqa: F811
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                                   "LOCATION": "codes"}}
    fill_cart(client, shop, customer)
    for n in range(11):
        response = client.post(url("ferry:checkout"), {
            **ADDRESS, "payment_method": "cod", "accept_policies": "on",
            "discount_code": f"GUESS{n}"})
    assert "Too many tries" in response.text
