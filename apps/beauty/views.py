import uuid
from datetime import date, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import get_language
from django.utils.translation import gettext as _

from apps.workflow.drafts import (
    clear_draft,
    draft_to_initial,
    load_draft,
    querydict_to_draft,
    save_draft,
)

from . import availability
from .enquiries import submit_enquiry
from .forms import EnquiryForm
from .models import Artist, GalleryItem, Service, ServiceCategory, TravelArea

DRAFT = "beauty_enquiry"


def service_list(request):
    services = Service.objects.published()
    groups = [
        (value, label, [s for s in services if s.category == value])
        for value, label in ServiceCategory.choices
    ]
    return render(request, "beauty/service_list.html", {
        "groups": [g for g in groups if g[2]],
        "travel_areas": TravelArea.objects.filter(is_active=True),
    })


def service_detail(request, slug):
    service = get_object_or_404(Service.objects.published(), slug=slug)
    return render(request, "beauty/service_detail.html", {
        "service": service,
        "gallery": service.gallery_items.filter(is_published=True)[:6],
        "travel_areas": TravelArea.objects.filter(is_active=True),
    })


def portfolio(request):
    items = GalleryItem.objects.published()
    category = request.GET.get("category", "")
    if category in ServiceCategory.values:
        items = items.filter(category=category)
    else:
        category = ""
    context = {"items": items, "categories": ServiceCategory.choices, "active": category}
    if request.htmx:
        return render(request, "beauty/_portfolio_grid.html", context)
    # Looks with a real "before" photo get a before/after slider above the grid.
    context["pairs"] = GalleryItem.objects.published().exclude(before_image="")[:4]
    return render(request, "beauty/portfolio.html", context)


def _parse_month(value: str, today: date) -> date:
    try:
        year, month = (int(p) for p in value.split("-", 1))
        first = date(year, month, 1)
    except (ValueError, AttributeError):
        # Default to the month of the first bookable date (tomorrow), so on the last day of a
        # month visitors don't land on a calendar with nothing left to request.
        return (today + timedelta(days=1)).replace(day=1)
    earliest = today.replace(day=1)
    latest = date(today.year + 1, today.month, 1)
    return min(max(first, earliest), latest)


def _shift(first: date, months: int) -> date:
    index = first.year * 12 + first.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def availability_view(request):
    today = timezone.localdate()
    first = _parse_month(request.GET.get("month", ""), today)
    earliest = today.replace(day=1)
    latest = date(today.year + 1, today.month, 1)
    prev_month, next_month = _shift(first, -1), _shift(first, 1)
    context = {
        "month": first,
        "weeks": availability.month_grid(Artist.default(), first.year, first.month, today),
        "prev_month": prev_month if prev_month >= earliest else None,
        "next_month": next_month if next_month <= latest else None,
    }
    if request.htmx:
        return render(request, "beauty/_calendar.html", context)
    return render(request, "beauty/availability.html", context)


def enquiry(request):
    """Guests can fill in the form; sending it requires an account. A guest's answers are kept
    in their session and restored after sign-in or sign-up."""
    services = Service.objects.published()
    restored = False
    if request.method == "POST":
        if not request.user.is_authenticated:
            save_draft(request, DRAFT, querydict_to_draft(request.POST))
            messages.info(request, _("Sign in or create an account to send your enquiry. "
                                     "We've kept everything you entered."))
            next_url = reverse("beauty:enquiry") + "?restore=1"
            return redirect(f"{reverse('account_login')}?{urlencode({'next': next_url})}")
        form = EnquiryForm(request.POST, request.FILES, services=services)
        if form.is_valid():
            work_request, created = submit_enquiry(
                customer=request.user, data=form.cleaned_data,
                language=(get_language() or "en")[:2])
            clear_draft(request, DRAFT)
            if created:
                messages.success(request, _("Your enquiry has been sent. Mimy will reply in your "
                                            "private chat."))
            return redirect(work_request.get_absolute_url())
    else:
        initial = {"submission_key": uuid.uuid4()}
        if request.user.is_authenticated and request.user.phone:
            initial["contact_phone"] = request.user.phone
        draft = load_draft(request, DRAFT)
        if draft:
            initial.update(draft_to_initial(draft))
            restored = True
        date_param = request.GET.get("date", "")
        try:
            initial.setdefault("event_date", date.fromisoformat(date_param))
        except ValueError:
            pass
        service_slug = request.GET.get("service")
        for service in services:
            if service.slug == service_slug and not draft:
                initial[f"service_{service.pk}"] = 1
        form = EnquiryForm(initial=initial, services=services)
    return render(request, "beauty/enquiry_form.html", {
        "form": form, "restored": restored,
        "needs_sign_in": not request.user.is_authenticated,
    })
