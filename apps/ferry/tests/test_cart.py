import pytest
from django.urls import reverse
from django.utils import translation

from apps.core.models import Business
from apps.ferry.cart import price_cart
from apps.ferry.models import (
    Cart,
    CartLine,
    DeliveryZone,
    FerryRequest,
    MeasurementField,
    OptionGroup,
    OptionValue,
    Product,
)
from apps.ferry.requests import share_summary
from apps.notifications.models import OutboxMessage
from apps.workflow.models import RequestKind, WorkRequest

pytestmark = pytest.mark.django_db


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


@pytest.fixture
def shop(site_content):
    """The silk saree has Colour (Crimson) from the shared fixture; add a size with a price
    difference, a custom lehenga with a starting price, and delivery areas."""
    saree = site_content["product"]
    colour = saree.option_groups.get()
    crimson = colour.values.get()
    gold = OptionValue.objects.create(group=colour, label_en="Gold", label_bn="সোনালি")
    size = OptionGroup.objects.create(product=saree, kind="size", name_en="Size",
                                      name_bn="সাইজ", sort_order=1)
    free = OptionValue.objects.create(group=size, label_en="Free size", label_bn="ফ্রি সাইজ")
    xl = OptionValue.objects.create(group=size, label_en="XL", price_delta_paisa=20_000)
    lehenga = Product.objects.create(
        slug="bridal-lehenga", category="outfit", availability="custom", name_en="Lehenga",
        name_bn="লেহেঙ্গা", base_price_paisa=2_500_000, price_is_starting=True,
        requires_measurements=True, is_listed=True)
    MeasurementField.objects.create(product=lehenga, label_en="Bust")
    dhaka = DeliveryZone.objects.create(name_en="Dhaka", name_bn="ঢাকা", fee_paisa=12_000)
    Business.objects.filter(slug="ferry").update(whatsapp_number="8801000000000",
                                                 messenger_url="https://m.me/ferry.example")
    return {"saree": saree, "colour": colour, "crimson": crimson, "gold": gold, "size": size,
            "free": free, "xl": xl, "lehenga": lehenga, "dhaka": dhaka}


def add(client, product, **options):
    data = {"quantity": options.pop("quantity", 1)}
    data.update({f"option-{group.pk}": value.pk for group, value in options.values()})
    return client.post(url("ferry:cart_add", product.slug), data)


def add_saree(client, shop, value=None, size=None, quantity=1):
    return add(client, shop["saree"], quantity=quantity,
               colour=(shop["colour"], value or shop["crimson"]),
               size=(shop["size"], size or shop["free"]))


def guest_cart(client):
    token = client.session.get("ferry_cart")
    return Cart.objects.get(token=token)


# --- adding and pricing --------------------------------------------------------------------

def test_guest_can_add_with_options_and_totals_are_right(client, shop):
    assert add_saree(client, shop, size=shop["xl"], quantity=2).status_code == 302
    add(client, shop["lehenga"])
    cart = guest_cart(client)
    cart.delivery_zone = shop["dhaka"]
    cart.save()
    priced = price_cart(cart)
    # saree ৳4,800 + XL ৳200 = ৳5,000 × 2; lehenga from ৳25,000; delivery ৳120
    assert [p.total_paisa for p in priced.lines] == [1_000_000, 2_500_000]
    assert priced.subtotal_paisa == 3_500_000 and priced.total_paisa == 3_512_000
    assert priced.has_estimates and priced.needs_measurements


@pytest.mark.parametrize(("lang", "total", "label"), [
    ("en", "৳35,120", "Size: XL"), ("bn", "৳৩৫,১২০", "সাইজ: XL"),
])
def test_cart_page_totals_in_both_languages(client, shop, lang, total, label):
    add_saree(client, shop, size=shop["xl"], quantity=2)
    add(client, shop["lehenga"])
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    page = client.get(url("ferry:cart", lang=lang)).text
    assert total in page and label in page


def test_same_choice_adds_to_the_same_line_and_quantity_is_capped(client, shop):
    add_saree(client, shop, quantity=6)
    add_saree(client, shop, quantity=6)
    add_saree(client, shop, value=shop["gold"])
    lines = list(guest_cart(client).lines.order_by("pk"))
    assert [line.quantity for line in lines] == [CartLine.MAX_QUANTITY, 1]


def test_required_options_and_foreign_values_are_rejected(client, shop):
    response = client.post(url("ferry:cart_add", shop["saree"].slug),
                           {f"option-{shop['colour'].pk}": shop["crimson"].pk})
    assert response.status_code == 400 and "Please choose a size" in response.text
    other = Product.objects.get(slug="unlisted")
    foreign = OptionValue.objects.create(
        group=OptionGroup.objects.create(product=other, kind="size", name_en="Size"),
        label_en="S")
    response = client.post(url("ferry:cart_add", shop["saree"].slug), {
        f"option-{shop['colour'].pk}": shop["crimson"].pk, f"option-{shop['size'].pk}": foreign.pk})
    assert response.status_code == 400
    assert not Cart.objects.exists() or not CartLine.objects.exists()


def test_unlisted_products_cannot_be_added(client, site_content):
    assert client.post(url("ferry:cart_add", "unlisted"), {}).status_code == 404


def test_items_that_become_unavailable_are_flagged_and_excluded(client, shop):
    add_saree(client, shop)
    add(client, shop["lehenga"])
    OptionValue.objects.filter(pk=shop["crimson"].pk).update(is_available=False)
    Product.objects.filter(pk=shop["lehenga"].pk).update(is_listed=False)
    priced = price_cart(guest_cart(client))
    assert all(p.problem for p in priced.lines)
    assert priced.subtotal_paisa == 0 and priced.has_problems


def test_quantity_update_and_remove(client, shop):
    add_saree(client, shop)
    line = CartLine.objects.get()
    client.post(url("ferry:cart_update"), {"line": line.pk, "quantity": 3})
    line.refresh_from_db()
    assert line.quantity == 3
    response = client.post(url("ferry:cart_update"), {"line": line.pk, "quantity": 0},
                           headers={"HX-Request": "true"})
    assert "<html" not in response.text and not CartLine.objects.exists()


def test_one_cart_cannot_touch_another(client, shop, customer):
    add_saree(client, shop)
    line = CartLine.objects.get()
    from django.test import Client

    other = Client()
    other.force_login(customer)
    other.post(url("ferry:cart_update"), {"line": line.pk, "quantity": 0})
    assert CartLine.objects.filter(pk=line.pk).exists()


# --- sign-in ------------------------------------------------------------------------------------

def test_guest_cart_survives_sign_in_and_merges(client, shop, customer):
    from apps.conftest import PASSWORD

    # The customer already has an account cart from another device.
    own = Cart.objects.create(user=customer)
    line = CartLine.objects.create(cart=own, product=shop["saree"], quantity=2,
                                   options_key=f"{shop['crimson'].pk},{shop['free'].pk}")
    line.options.set([shop["crimson"], shop["free"]])
    add_saree(client, shop, quantity=1)          # same item as a guest
    add(client, shop["lehenga"])                  # and a new one
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    response = client.post(url("account_login"), {"login": customer.email,
                                                  "password": PASSWORD})
    assert response.status_code == 302
    cart = Cart.objects.get(user=customer)
    assert Cart.objects.count() == 1
    assert sorted(line.quantity for line in cart.lines.all()) == [1, 3]
    assert cart.delivery_zone == shop["dhaka"]
    assert price_cart(cart).count == 4


# --- sharing --------------------------------------------------------------------------------

@pytest.fixture
def ready_cart(client, shop, customer):
    client.force_login(customer)
    add_saree(client, shop, size=shop["xl"])
    add(client, shop["lehenga"])
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    return client


def test_guests_must_sign_in_to_share(client, shop):
    add_saree(client, shop)
    client.post(url("ferry:cart_update"), {"zone": shop["dhaka"].pk})
    response = client.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    assert response.status_code == 302 and "/auth/login/" in response["Location"]
    assert not WorkRequest.objects.exists()


def test_sharing_needs_a_delivery_area(client, shop, customer):
    client.force_login(customer)
    add_saree(client, shop)
    client.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    assert not WorkRequest.objects.exists()


def test_share_creates_one_request_with_a_snapshot(ready_cart, shop, customer):
    response = ready_cart.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    request = WorkRequest.objects.get()
    assert request.kind == RequestKind.FERRY and request.reference.startswith("FR-")
    assert response["Location"].startswith(url("ferry:share", request.reference))
    detail = request.ferryrequest
    assert detail.channel == "whatsapp" and detail.delivery_area_en == "Dhaka"
    assert detail.subtotal_paisa == 3_000_000 and detail.total_paisa == 3_012_000
    assert detail.has_estimates
    first = detail.lines.first()
    assert first.options_en == "Colour: Crimson · Size: XL" and first.unit_price_paisa == 500_000
    assert OutboxMessage.objects.filter(template="ferry_request_received").count() == 1
    # Sharing the same cart again (e.g. then on Messenger) reuses the reference.
    ready_cart.post(url("ferry:cart_share"), {"channel": "messenger"})
    assert WorkRequest.objects.count() == 1
    # Changing the cart and sharing again is a new request.
    add_saree(ready_cart, shop, value=shop["gold"])
    ready_cart.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    assert WorkRequest.objects.count() == 2


def test_snapshot_does_not_change_with_the_catalogue(ready_cart, shop):
    ready_cart.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    Product.objects.filter(pk=shop["saree"].pk).update(name_en="Renamed", base_price_paisa=1)
    line = FerryRequest.objects.get().lines.first()
    assert line.product_name_en == "Silk saree" and line.unit_price_paisa == 500_000


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_shared_summary_is_safe_to_forward(ready_cart, shop, customer, lang):
    customer.full_name = "Ayesha Rahman"
    customer.save()
    ready_cart.post(url("ferry:cart_share", lang=lang), {"channel": "whatsapp"})
    detail = FerryRequest.objects.get()
    text = share_summary(detail, lang)
    assert detail.request.reference in text
    for private in ("Ayesha", customer.email, "+880", "Bust", "/private/", "http"):
        assert private not in text, private
    assert ("৳৩০,১২০" if lang == "bn" else "৳30,120") in text
    if lang == "bn":
        assert "১. " in text and "× ১" in text and "1." not in text
    page = ready_cart.get(url("ferry:share", detail.request.reference, lang=lang)
                          + "?channel=whatsapp").text
    assert "https://wa.me/8801000000000?text=" in page


def test_messenger_page_offers_copy_and_open(ready_cart):
    ready_cart.post(url("ferry:cart_share"), {"channel": "messenger"})
    ref = WorkRequest.objects.get().reference
    page = ready_cart.get(url("ferry:share", ref) + "?channel=messenger").text
    assert 'data-copy-target="share-text"' in page and "https://m.me/ferry.example" in page


def test_share_page_and_request_are_private(ready_cart, other_customer, client):
    ready_cart.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    ref = WorkRequest.objects.get().reference
    client.force_login(other_customer)
    assert client.get(url("ferry:share", ref)).status_code == 404
    assert client.get(url("account:request_detail", ref)).status_code == 404


def test_request_shows_in_orders_and_staff_can_find_it(ready_cart, manager, client):
    ready_cart.post(url("ferry:cart_share"), {"channel": "whatsapp"})
    ref = WorkRequest.objects.get().reference
    orders = ready_cart.get(url("account:orders")).text
    assert ref in orders and "Silk saree" in orders
    client.force_login(manager)
    found = client.get(reverse("dashboard:inbox"), {"q": ref.lower()}).text
    assert ref in found
    none = client.get(reverse("dashboard:inbox"), {"q": "MT-1999"}).text
    assert '0 results for "MT-1999"' in none
    detail = client.get(reverse("dashboard:request_detail", args=[ref])).text
    assert "Order request" in detail and "Colour: Crimson · Size: XL" in detail


def test_header_shows_cart_count(client, shop):
    add_saree(client, shop, quantity=2)
    page = client.get(url("ferry:landing")).text
    assert 'text-ink">2<span class="sr-only"> items</span>' in page


def test_old_guest_carts_are_cleaned_up(client, shop, customer):
    from datetime import timedelta

    from django.utils import timezone

    from apps.ferry.tasks import delete_old_guest_carts

    add_saree(client, shop)
    Cart.objects.create(user=customer)
    Cart.objects.update(updated_at=timezone.now() - timedelta(days=31))
    delete_old_guest_carts()
    assert list(Cart.objects.values_list("user", flat=True)) == [customer.pk]


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_ferry_pages_pass_the_accessibility_audit(ready_cart, shop, manager, client, lang):
    from apps.core.tests.test_accessibility import audit

    pages = {"cart": ready_cart.get(url("ferry:cart", lang=lang)).text,
             "product errors": ready_cart.post(url("ferry:cart_add", shop["saree"].slug,
                                                   lang=lang), {}).text}
    ready_cart.post(url("ferry:cart_share", lang=lang), {"channel": "messenger"})
    ref = WorkRequest.objects.get().reference
    pages["share"] = ready_cart.get(url("ferry:share", ref, lang=lang)).text
    pages["orders"] = ready_cart.get(url("account:orders", lang=lang)).text
    pages["request"] = ready_cart.get(url("account:request_detail", ref, lang=lang)).text
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    pages["staff"] = client.get(reverse("dashboard:request_detail", args=[ref])).text
    pages["inbox search"] = client.get(reverse("dashboard:inbox"), {"q": ref}).text
    assert {name: audit(html) for name, html in pages.items() if audit(html)} == {}


def test_opening_the_add_address_goes_back_to_the_product(client, shop):
    response = client.get(url("ferry:cart_add", shop["saree"].slug, lang="bn"))
    assert response.status_code == 302
    assert response["Location"] == url("ferry:product_detail", shop["saree"].slug, lang="bn")
