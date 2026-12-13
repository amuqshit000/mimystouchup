"""Staff: read, publish or decline customer reviews, and manage discount codes."""

from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.audit.models import AuditEvent
from apps.promotions.forms import DiscountCodeForm
from apps.promotions.models import DiscountCode
from apps.reviews.forms import ModerateForm
from apps.reviews.models import Review
from apps.reviews.services import moderate

from .views import SECTIONS

REVIEW_FILTERS = {
    "pending": Q(status=Review.Status.PENDING),
    "published": Q(status=Review.Status.PUBLISHED),
    "rejected": Q(status=Review.Status.REJECTED),
    "all": Q(),
}


@staff_required
def review_list(request):
    show = request.GET.get("show", "pending")
    if show not in REVIEW_FILTERS:
        show = "pending"
    brand = request.GET.get("brand", "")
    reviews = Review.objects.filter(REVIEW_FILTERS[show]).select_related(
        "business", "request", "customer", "moderated_by").order_by("-submitted_at")
    if brand in ("touchup", "ferry"):
        reviews = reviews.filter(business__slug=brand)
    else:
        brand = ""
    published = Review.objects.published()
    return render(request, "dashboard/reviews.html", {
        "sections": SECTIONS, "reviews": list(reviews[:100]), "show": show, "brand": brand,
        "filters": [("pending", _("Waiting for approval")), ("published", _("Published")),
                    ("rejected", _("Not published")), ("all", _("All"))],
        "summaries": [(_("Mimy's Touchup"), published.for_brand("touchup").summary()),
                      (_("Ferry"), published.for_brand("ferry").summary())],
    })


@staff_required
@require_POST
def review_action(request, pk):
    review = get_object_or_404(Review, pk=pk)
    action = request.POST.get("action")
    form = ModerateForm(request.POST)
    if action not in ("publish", "reject") or not form.is_valid():
        messages.error(request, _("Please check the reply and try again."))
    else:
        moderate(review_id=review.pk, staff=request.user, publish=action == "publish",
                 reply=form.cleaned_data["reply"], note=form.cleaned_data["note"],
                 http_request=request)
        messages.success(request, _("Review published.") if action == "publish"
                         else _("Review hidden. The customer can edit it and send it again."))
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = "dashboard:reviews"
    return redirect(target)


# --- discount codes ------------------------------------------------------------------------------

@staff_required
def promotion_list(request):
    codes = (DiscountCode.objects.annotate(
        used=Count("redemptions", filter=Q(redemptions__released_at__isnull=True)),
        saved=Sum("redemptions__discount_paisa",
                  filter=Q(redemptions__released_at__isnull=True))))
    return render(request, "dashboard/promotions.html", {
        "sections": SECTIONS, "codes": codes})


@staff_required
def promotion_form(request, pk=None):
    code = get_object_or_404(DiscountCode, pk=pk) if pk else None
    if request.method == "POST":
        form = DiscountCodeForm(request.POST, instance=code)
        if form.is_valid():
            before = _code_snapshot(code) if code else {}
            if code is None:
                form.instance.created_by = request.user
            saved = form.save()
            AuditEvent.record(request, "discount.saved", saved, before=before,
                              after=_code_snapshot(saved))
            messages.success(request, _("Discount code %(code)s saved.") % {"code": saved.code})
            return redirect("dashboard:promotions")
    else:
        form = DiscountCodeForm(instance=code)
    redemptions = (code.redemptions.select_related("order__request", "customer")[:50]
                   if code else [])
    return render(request, "dashboard/promotion_form.html", {
        "sections": SECTIONS, "form": form, "code": code, "redemptions": redemptions})


def _code_snapshot(code: DiscountCode) -> dict:
    return {"code": code.code, "kind": code.kind, "percent": code.percent,
            "amount_paisa": code.amount_paisa, "eligibility": code.eligibility,
            "starts_on": code.starts_on.isoformat() if code.starts_on else None,
            "ends_on": code.ends_on.isoformat() if code.ends_on else None,
            "max_redemptions": code.max_redemptions, "is_active": code.is_active}
