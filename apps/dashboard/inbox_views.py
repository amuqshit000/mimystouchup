"""Staff inbox, request pages, chat and photo review. Every view is staff_required."""

from django import forms
from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_GET, require_POST

from apps.accounts.permissions import staff_required
from apps.core.models import Business
from apps.workflow.chat import mark_read, release, take_over, threads_with_unread
from apps.workflow.commands import staff_decline, staff_start_discussion
from apps.workflow.models import OPEN_STATUSES, Photo, RequestStatus, Thread, WorkRequest
from apps.workflow.moderation import staff_review_photo
from apps.workflow.views import (
    MessageForm,
    handle_message_post,
    poll_response,
    thread_messages,
    waiting_ids,
)

from .booking_views import booking_context
from .order_views import ferry_context
from .views import SECTIONS

FILTERS = [
    ("open", gettext_lazy("Open")),
    ("unread", gettext_lazy("Unread")),
    ("needs_human", gettext_lazy("Needs a person")),
    ("all", gettext_lazy("All")),
]


class DeclineForm(forms.Form):
    reason = forms.CharField(label=gettext_lazy("Message to the customer"),
                             required=False, max_length=500,
                             widget=forms.Textarea(attrs={"rows": 3}))


def _ctx(**extra):
    return {"sections": SECTIONS, **extra}


@staff_required
def inbox(request):
    brand = request.GET.get("brand", "")
    show = request.GET.get("show", "open")
    threads = Thread.objects.select_related(
        "request", "request__business", "request__customer", "staff_owner",
        "request__beautyenquiry", "request__ferryrequest")
    q = " ".join(request.GET.get("q", "").split())[:100]
    if q:
        threads = threads.filter(
            Q(request__reference__iexact=q) | Q(request__reference__icontains=q)
            | Q(request__customer__full_name__icontains=q)
            | Q(request__customer__email__icontains=q)
            | Q(request__customer__phone__icontains=q.replace(" ", "")))
    if brand in Business.Slug.values:
        threads = threads.filter(request__business__slug=brand)
    threads = threads_with_unread(threads, request.user)
    if show == "open":
        threads = threads.filter(request__status__in=OPEN_STATUSES)
    elif show == "unread":
        threads = threads.filter(unread__gt=0)
    elif show == "needs_human":
        threads = threads.filter(needs_human=True)
    else:
        show = "all"
    return render(request, "dashboard/inbox.html", _ctx(
        threads=threads.order_by("-last_message_at"), brand=brand, show=show, q=q,
        filters=FILTERS, brands=Business.objects.filter(is_active=True)))


def _staff_request(reference) -> WorkRequest:
    return get_object_or_404(
        WorkRequest.objects.select_related("business", "customer", "thread"),
        reference=reference)


@staff_required
def request_detail(request, reference):
    work_request = _staff_request(reference)
    thread = work_request.thread
    post_url = reverse("dashboard:request_thread", args=[reference])
    items = list(thread_messages(thread))
    mark_read(thread, request.user)
    return render(request, "dashboard/request_detail.html", _ctx(
        req=work_request, detail=work_request.detail, thread=thread,
        events=work_request.events.select_related("actor"),
        photos=work_request.photos.filter(message__isnull=True),
        items=items, last_id=items[-1].pk if items else 0, pending_list=waiting_ids(items),
        form=MessageForm(), decline_form=DeclineForm(), post_url=post_url,
        poll_url=reverse("dashboard:request_thread_poll", args=[reference]),
        viewer_is_staff=True, poll_seconds=settings.CHAT_POLL_SECONDS,
        thread_closed=not work_request.is_open,
        can_discuss=work_request.status == RequestStatus.RECEIVED,
        can_decline=work_request.status in OPEN_STATUSES - {RequestStatus.CONFIRMED},
        **booking_context(work_request),
        **ferry_context(work_request),
    ))


@staff_required
@require_POST
def request_thread(request, reference):
    work_request = _staff_request(reference)
    return handle_message_post(
        request, work_request.thread,
        reverse("dashboard:request_detail", args=[reference]) + "#chat")


@staff_required
@require_GET
def request_thread_poll(request, reference):
    work_request = _staff_request(reference)
    return poll_response(request, work_request.thread,
                         reverse("dashboard:request_thread_poll", args=[reference]),
                         viewer_is_staff=True)


@staff_required
@require_POST
def request_action(request, reference):
    work_request = _staff_request(reference)
    action = request.POST.get("action")
    ok = False
    if action == "discuss":
        ok = staff_start_discussion(reference=reference, staff=request.user)
    elif action == "decline":
        form = DeclineForm(request.POST)
        reason = form.cleaned_data["reason"] if form.is_valid() else ""
        ok = staff_decline(reference=reference, staff=request.user, reason=reason,
                           request_obj=request)
    elif action == "take_over":
        take_over(thread=work_request.thread, staff=request.user)
        ok = True
    elif action == "release":
        release(thread=work_request.thread)
        ok = True
    if ok:
        messages.success(request, _("Done."))
    else:
        messages.error(request, _("That action isn't possible for this request any more."))
    return redirect("dashboard:request_detail", reference=reference)


@staff_required
def moderation(request):
    photos = (Photo.objects.filter(Q(status=Photo.Status.HELD) | Q(status=Photo.Status.PENDING))
              .select_related("request", "request__business", "uploaded_by")
              .order_by("created_at"))
    recent = (Photo.objects.filter(status__in=[Photo.Status.APPROVED, Photo.Status.REJECTED],
                                   reviewed_by__isnull=False)
              .select_related("request", "reviewed_by").order_by("-reviewed_at")[:12])
    return render(request, "dashboard/moderation.html", _ctx(photos=photos, recent=recent))


@staff_required
@require_POST
def moderate(request, uuid):
    decision = request.POST.get("decision")
    if decision not in ("approve", "reject"):
        messages.error(request, _("Choose approve or reject."))
        return redirect("dashboard:moderation")
    photo = staff_review_photo(photo_uuid=uuid, staff=request.user,
                               approve=decision == "approve",
                               reason=request.POST.get("reason", ""), http_request=request)
    if photo is None:
        messages.error(request, _("Photo not found."))
    else:
        messages.success(request, _("Photo approved.") if decision == "approve"
                         else _("Photo rejected. The customer can send a different one."))
    return redirect(request.POST.get("next") or "dashboard:moderation")
