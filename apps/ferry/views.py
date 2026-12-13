import uuid
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.billing.models import PaymentMethod
from apps.core.models import Business
from apps.core.ratelimit import allow
from apps.core.translation import current_language
from apps.promotions.services import DiscountError, evaluate
from apps.reviews.services import published_for
from apps.workflow.models import RequestKind, WorkRequest

from . import cart as carts
from .forms import CheckoutForm, QuoteRequestForm
from .models import DeliveryZone, FerryRequest, OptionGroup, OptionValue, Product, ProductCategory
from .orders import (
    CartChanged,
    CodeRejected,
    DeliveryDetails,
    OrderError,
    checkout_blockers,
    latest_delivery_details,
    payment_plan,
    place_order,
)
from .requests import (
    ShareError,
    cart_signature,
    save_cart_as_request,
    share_summary,
    submit_quote_request,
    whatsapp_link,
)


def landing(request):
    products = Product.objects.listed().prefetch_related("images")
    category = request.GET.get("category", "")
    if category in ProductCategory.values:
        products = products.filter(category=category)
    else:
        category = ""
    context = {
        "products": products,
        "categories": ProductCategory.choices,
        "active": category,
        "brand": "ferry",
    }
    if request.htmx:
        return render(request, "ferry/_product_grid.html", context)
    business = Business.ferry()
    listed = Product.objects.listed().prefetch_related("images")
    context.update({"reviews": published_for("ferry"),
                    "checkout_on": bool(business and business.checkout_enabled),
                    "hero_products": _hero_products(listed),
                    "new_in": list(listed.order_by("-pk")[:8]),
                    "category_tiles": [(value, label, listed.filter(category=value).first())
                                       for value, label in ProductCategory.choices]})
    return render(request, "ferry/landing.html", context)


def _hero_products(listed, limit=5):
    """Featured pieces first, topped up with the rest, for the landing slider."""
    featured = list(listed.filter(is_featured=True)[:limit])
    rest = list(listed.exclude(pk__in=[p.pk for p in featured])[:limit - len(featured)])
    return featured + rest


def _product(slug):
    return get_object_or_404(
        Product.objects.listed().prefetch_related(
            "images",
            "measurement_fields",
            Prefetch("option_groups", queryset=OptionGroup.objects.prefetch_related(
                Prefetch("values", queryset=OptionValue.objects.filter(is_available=True)))),
        ),
        slug=slug,
    )


def _product_page(request, product, *, errors=None, chosen=None, quantity=1, status=200):
    related = (Product.objects.listed().filter(category=product.category)
               .exclude(pk=product.pk).prefetch_related("images")[:3])
    return render(request, "ferry/product_detail.html", {
        "product": product, "related": related, "brand": "ferry",
        "errors": errors or {}, "chosen": {str(k): v for k, v in (chosen or {}).items()},
        "quantity": quantity, "max_quantity": range(1, carts.CartLine.MAX_QUANTITY + 1),
    }, status=status)


def product_detail(request, slug):
    return _product_page(request, _product(slug))


def cart_add(request, slug):
    product = _product(slug)
    if request.method != "POST":  # e.g. switching language on a page with form errors
        return redirect(product.get_absolute_url())
    chosen = {g.pk: request.POST.get(f"option-{g.pk}", "") for g in product.option_groups.all()}
    try:
        quantity = max(1, min(int(request.POST.get("quantity", 1)), carts.CartLine.MAX_QUANTITY))
    except ValueError:
        quantity = 1
    values, errors = carts.validate_selection(product, chosen)
    if errors:
        return _product_page(request, product, errors=errors, chosen=chosen, quantity=quantity,
                             status=400)
    try:
        carts.add_to_cart(carts.get_cart(request, create=True), product, values, quantity)
    except carts.CartError as exc:
        messages.error(request, str(exc))
        return redirect("ferry:cart")
    # Shown next to the Add to cart button (not at the top of the page), with a link to the cart.
    messages.success(request, _("Added to your cart."), extra_tags="cart-added")
    return redirect(product.get_absolute_url() + "#added")


def _cart_context(request):
    priced = carts.price_cart(carts.get_cart(request))
    business = Business.ferry()
    return {"brand": "ferry", "priced": priced,
            "zones": DeliveryZone.objects.filter(is_active=True),
            "ferry_business": business,
            "checkout_on": bool(business and business.checkout_enabled),
            "can_checkout": not checkout_blockers(priced, business),
            "needs_quote": priced.has_estimates or priced.needs_measurements,
            "lang": current_language()}


def cart(request):
    if request.htmx:
        return render(request, "ferry/_cart_body.html", _cart_context(request))
    return render(request, "ferry/cart.html", _cart_context(request))


@require_POST
def cart_update(request):
    cart_obj = carts.get_cart(request)
    if cart_obj is not None:
        if "zone" in request.POST:
            carts.set_zone(cart_obj, request.POST.get("zone"))
        if "line" in request.POST:
            try:
                carts.set_quantity(cart_obj, int(request.POST["line"]),
                                   int(request.POST.get("quantity", 0)))
            except ValueError:
                pass
    if request.htmx:
        return render(request, "ferry/_cart_body.html", _cart_context(request))
    return redirect("ferry:cart")


@require_POST
def cart_share(request):
    channel = request.POST.get("channel")
    if channel not in (FerryRequest.Channel.WHATSAPP, FerryRequest.Channel.MESSENGER):
        return redirect("ferry:cart")
    if not request.user.is_authenticated:
        messages.info(request, _("Please sign in or create an account to send your cart. "
                                 "Your cart will be waiting here."))
        return redirect(f"{reverse('account_login')}?{urlencode({'next': reverse('ferry:cart')})}")
    priced = carts.price_cart(carts.get_cart(request))
    try:
        work_request, _created = save_cart_as_request(
            user=request.user, priced=priced, channel=channel, language=current_language())
    except ShareError as exc:
        messages.error(request, str(exc))
        return redirect("ferry:cart")
    return redirect(f"{reverse('ferry:share', args=[work_request.reference])}?"
                    f"{urlencode({'channel': channel})}")


def share(request, reference):
    """After saving: the summary to send, with WhatsApp / Messenger buttons."""
    if not request.user.is_authenticated:
        return redirect(f"{reverse('account_login')}?{urlencode({'next': request.path})}")
    work_request = get_object_or_404(
        WorkRequest.objects.filter(customer=request.user, kind=RequestKind.FERRY)
        .select_related("ferryrequest"), reference=reference)
    business = Business.ferry()
    language = current_language()
    text = share_summary(work_request.ferryrequest, language)
    channel = request.GET.get("channel", FerryRequest.Channel.WHATSAPP)
    return render(request, "ferry/share.html", {
        "brand": "ferry", "req": work_request, "detail": work_request.ferryrequest,
        "summary": text, "channel": channel, "whatsapp_url": whatsapp_link(business, text),
        "messenger_url": business.messenger_url if business else ""})


# --- checkout ----------------------------------------------------------------------------------

CHECKOUT_SESSION_KEY = "ferry_checkout"


def _sign_in_first(request, message, next_url):
    messages.info(request, message)
    return redirect(f"{reverse('account_login')}?{urlencode({'next': next_url})}")


def _has_policies(business) -> bool:
    return bool(business and business.policy_paragraphs())


def _plans(priced, business, discount_paisa: int = 0) -> dict:
    """Both payment options for this cart, to show what each costs upfront."""
    plans = {}
    for method in PaymentMethod.values:
        plans[method] = payment_plan(
            items_paisa=priced.subtotal_paisa, discount_paisa=discount_paisa,
            delivery_fee_paisa=priced.delivery_fee_paisa, method=method,
            advance_percent=business.cod_advance_percent if method == PaymentMethod.COD
            else None)
    return plans


def _checkout_ready(request):
    """(priced, business) or a redirect back to the cart with the reason."""
    business = Business.ferry()
    priced = carts.price_cart(carts.get_cart(request))
    blockers = checkout_blockers(priced, business)
    if blockers:
        messages.error(request, blockers[0])
        return None, None, redirect("ferry:cart")
    return priced, business, None


def checkout(request):
    if not request.user.is_authenticated:
        return _sign_in_first(request, _("Please sign in or create an account to check out. "
                                         "Your cart will be waiting."), reverse("ferry:checkout"))
    priced, business, back = _checkout_ready(request)
    if back:
        return back
    draft = request.session.get(CHECKOUT_SESSION_KEY) or {}
    has_policies = _has_policies(business)
    if request.method == "POST":
        form = CheckoutForm(request.POST, has_policies=has_policies)
        code = ""
        if form.is_valid() and form.cleaned_data.get("discount_code"):
            # Codes are short: limit guesses (10 tries per 15 minutes per account).
            if not allow(f"discount:{request.user.pk}", 10, 15 * 60):
                form.add_error("discount_code", _("Too many tries. Please wait a few minutes "
                                                  "and try again."))
            else:
                try:
                    code = evaluate(form.cleaned_data["discount_code"], user=request.user,
                                    items_paisa=priced.subtotal_paisa).code.code
                except DiscountError as exc:
                    form.add_error("discount_code", str(exc))
        if form.is_valid():
            details = DeliveryDetails.from_cleaned(form.cleaned_data)
            request.session[CHECKOUT_SESSION_KEY] = {
                **details.as_dict(), "payment_method": form.cleaned_data["payment_method"],
                "discount_code": code,
                "submission_key": draft.get("submission_key") or str(uuid.uuid4())}
            return redirect("ferry:checkout_review")
    else:
        initial = {"recipient_name": request.user.get_full_name(),
                   "recipient_phone": request.user.phone,
                   "payment_method": PaymentMethod.COD}
        initial.update(latest_delivery_details(request.user))
        initial.update({k: v for k, v in draft.items() if k != "submission_key"})
        if draft:
            initial["accept_policies"] = True
        form = CheckoutForm(initial=initial, has_policies=has_policies)
    return render(request, "ferry/checkout.html", {
        "brand": "ferry", "form": form, "priced": priced, "plans": _plans(priced, business),
        "business": business, "advance_percent": business.cod_advance_percent,
        "lang": current_language()})


def checkout_review(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('account_login')}?"
                        f"{urlencode({'next': reverse('ferry:checkout')})}")
    draft = request.session.get(CHECKOUT_SESSION_KEY)
    if request.method == "POST":
        key = request.POST.get("submission_key", "")
        try:
            key = uuid.UUID(key)
        except ValueError:
            return redirect("ferry:checkout")
        placed = WorkRequest.objects.filter(customer=request.user, submission_key=key).first()
        if placed:  # a second click after the order went through
            return redirect(placed.get_absolute_url() + "#order")
    if not draft:
        return redirect("ferry:checkout")
    priced, business, back = _checkout_ready(request)
    if back:
        return back
    details = DeliveryDetails(**{k: draft[k] for k in (
        "recipient_name", "recipient_phone", "address", "district", "delivery_notes")})
    method = draft["payment_method"]
    code = draft.get("discount_code", "")
    offer = None
    if code:
        try:
            offer = evaluate(code, user=request.user, items_paisa=priced.subtotal_paisa)
        except DiscountError as exc:
            draft["discount_code"] = ""
            request.session[CHECKOUT_SESSION_KEY] = draft
            messages.error(request, str(exc))
            return redirect("ferry:checkout")
    discount = offer.discount_paisa if offer else 0
    if request.method == "POST":
        try:
            expected = int(request.POST.get("discount", "0"))
        except ValueError:
            expected = -1
        try:
            work_request, _created = place_order(
                user=request.user, details=details, payment_method=method,
                submission_key=uuid.UUID(draft["submission_key"]), language=current_language(),
                expected_signature=request.POST.get("signature"), discount_code=code,
                expected_discount_paisa=expected, http_request=request)
        except CodeRejected as exc:
            draft["discount_code"] = ""
            request.session[CHECKOUT_SESSION_KEY] = draft
            messages.error(request, str(exc))
            return redirect("ferry:checkout")
        except CartChanged as exc:
            messages.warning(request, str(exc))
            return redirect("ferry:checkout_review")
        except OrderError as exc:
            messages.error(request, str(exc))
            return redirect("ferry:cart")
        request.session.pop(CHECKOUT_SESSION_KEY, None)
        messages.success(request, _("Thank you! Your order is placed. The bKash payment "
                                    "details are shown below."))
        return redirect(work_request.get_absolute_url() + "#payments")
    return render(request, "ferry/checkout_review.html", {
        "brand": "ferry", "priced": priced, "details": details, "method": method,
        "plan": _plans(priced, business, discount)[method], "offer": offer,
        "discount_paisa": discount, "submission_key": draft["submission_key"],
        "signature": cart_signature(priced, request.user), "lang": current_language()})


def quote_request(request):
    """Ask Ferry for a quote on the website, with measurements and reference photos."""
    if not request.user.is_authenticated:
        return _sign_in_first(request, _("Please sign in or create an account to ask for a "
                                         "quote. Your cart will be waiting."),
                              reverse("ferry:quote_request"))
    priced = carts.price_cart(carts.get_cart(request))
    if not priced.ok_lines or priced.has_problems or priced.zone is None:
        messages.error(request, _("Please check your cart and choose a delivery area first."))
        return redirect("ferry:cart")
    if request.method == "POST":
        form = QuoteRequestForm(request.POST, request.FILES, priced=priced)
        if form.is_valid():
            data = form.cleaned_data
            work_request, created = submit_quote_request(
                user=request.user, priced=priced, measurements=data["measurements"],
                notes=data.get("notes", ""), photos=data["processed_photos"],
                submission_key=data["submission_key"], language=current_language())
            if created:
                messages.success(request, _("Your request has been sent. Ferry will reply with "
                                            "a quote in your private chat."))
            return redirect(work_request.get_absolute_url())
    else:
        form = QuoteRequestForm(initial={"submission_key": uuid.uuid4()}, priced=priced)
    return render(request, "ferry/quote_request.html", {
        "brand": "ferry", "form": form, "priced": priced, "lang": current_language()})


def policies(request):
    business = Business.ferry()
    return render(request, "ferry/policies.html", {
        "brand": "ferry", "business": business,
        "paragraphs": business.policy_paragraphs() if business else [],
        "advance_percent": business.cod_advance_percent if business else 30})
