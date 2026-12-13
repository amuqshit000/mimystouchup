"""Customer chat pages and the access-checked private photo endpoint.

Every view resolves the request through requests_visible_to(user): a customer can only reach
their own threads and photos, whatever URL they type. Unknown and forbidden look the same (404).
"""

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_GET

from apps.core.ratelimit import allow

from .chat import mark_read, post_message, threads_with_unread
from .forms import MultiplePhotoField
from .models import Photo, Thread
from .photos import validate_uploads
from .services import requests_visible_to


class MessageForm(forms.Form):
    body = forms.CharField(label=gettext_lazy("Message"), required=False, max_length=4000,
                           widget=forms.Textarea(attrs={"rows": 3}))
    photos = MultiplePhotoField(label=gettext_lazy("Add photos"))

    def clean(self):
        data = super().clean()
        if not (data.get("body") or "").strip() and not data.get("photos"):
            raise ValidationError(_("Write a message or add a photo."), code="empty")
        try:
            data["processed_photos"] = validate_uploads(data.get("photos") or [])
        except ValidationError as exc:
            self.add_error("photos", exc)
        return data


# --- shared helpers (also used by the staff dashboard) -----------------------------------------

def thread_messages(thread: Thread, after: int = 0):
    return (thread.messages.filter(pk__gt=after).select_related("author")
            .prefetch_related("photos"))


def handle_message_post(request, thread: Thread, redirect_url: str):
    """POST a message. htmx: returns the (possibly empty) error fragment and triggers a poll.
    Without JavaScript: redirects back to the thread (errors shown as flash messages)."""
    user = request.user
    form = MessageForm(request.POST, request.FILES)
    error = ""
    if not allow(f"chat:{user.pk}", settings.CHAT_MESSAGES_PER_MINUTE, 60):
        error = _("You're sending messages very quickly. Please wait a minute and try again.")
    elif request.FILES and not allow(f"photos:{user.pk}", settings.PHOTO_UPLOADS_PER_HOUR, 3600):
        error = _("You've uploaded a lot of photos in the last hour. Please try again later.")
    elif not form.is_valid():
        error = " ".join(" ".join(errs) for errs in form.errors.values())
    else:
        post_message(thread=thread, author=user, body=form.cleaned_data.get("body", ""),
                     processed_photos=form.cleaned_data["processed_photos"])
    if request.htmx:
        response = render(request, "workflow/_composer_errors.html", {"error": error})
        if not error:
            response["HX-Trigger"] = "chat-sent"
        return response
    if error:
        messages.error(request, error)
    return redirect(redirect_url)


def poll_response(request, thread: Thread, poll_url: str, viewer_is_staff: bool):
    try:
        after = int(request.GET.get("after", 0))
    except ValueError:
        after = 0
    new = list(thread_messages(thread, after))
    last_id = new[-1].pk if new else after
    if new:
        mark_read(thread, request.user)
    # Photos change status after moderation. Messages shown with a photo still waiting are
    # re-sent (out of band) once every photo in them has been decided.
    asked = [int(i) for i in request.GET.getlist("pending") if i.isdigit()][:50]
    previous = list(thread.messages.filter(pk__in=asked, pk__lte=after)
                    .select_related("author").prefetch_related("photos")) if asked else []
    resolved = [m for m in previous if not has_waiting_photo(m)]
    still_waiting = [m.pk for m in previous if has_waiting_photo(m)]
    return render(request, "workflow/_poll.html", {
        "thread": thread, "new_messages": new, "updated_messages": resolved,
        "last_id": last_id, "pending_list": still_waiting + waiting_ids(new),
        "poll_url": poll_url, "viewer_is_staff": viewer_is_staff,
        "poll_seconds": settings.CHAT_POLL_SECONDS,
    })


WAITING = {Photo.Status.PENDING, Photo.Status.HELD}


def has_waiting_photo(message) -> bool:
    return any(p.status in WAITING for p in message.photos.all())


def waiting_ids(messages) -> list[int]:
    return [m.pk for m in messages if has_waiting_photo(m)]


# --- customer pages -------------------------------------------------------------------------

def _customer_thread(request, reference) -> Thread:
    work_request = get_object_or_404(
        requests_visible_to(request.user).filter(customer=request.user), reference=reference)
    return work_request.thread


@login_required
def customer_inbox(request):
    threads = threads_with_unread(
        Thread.objects.filter(request__customer=request.user)
        .select_related("request", "request__business"), request.user
    ).order_by("-last_message_at")
    return render(request, "accounts/messages.html", {"section": "messages", "threads": threads})


@login_required
def customer_thread(request, reference):
    thread = _customer_thread(request, reference)
    url = reverse("account:thread", args=[reference])
    if request.method == "POST":
        return handle_message_post(request, thread, url)
    items = list(thread_messages(thread))
    mark_read(thread, request.user)
    return render(request, "workflow/thread.html", {
        "section": "messages", "thread": thread, "req": thread.request,
        "items": items, "last_id": items[-1].pk if items else 0, "form": MessageForm(),
        "pending_list": waiting_ids(items),
        "poll_url": reverse("account:thread_poll", args=[reference]),
        "viewer_is_staff": False, "poll_seconds": settings.CHAT_POLL_SECONDS,
    })


@login_required
@require_GET
def customer_thread_poll(request, reference):
    thread = _customer_thread(request, reference)
    return poll_response(request, thread, reverse("account:thread_poll", args=[reference]),
                         viewer_is_staff=False)


# --- private photos -------------------------------------------------------------------------

@login_required
@require_GET
def photo(request, uuid):
    photo = get_object_or_404(Photo.objects.select_related("request"), uuid=uuid)
    if not requests_visible_to(request.user).filter(pk=photo.request_id).exists():
        raise Http404
    if not request.user.is_business_staff and photo.status != Photo.Status.APPROVED:
        raise Http404
    try:
        fh = photo.file.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404 from None
    response = FileResponse(fh, content_type=photo.content_type)
    response["Content-Disposition"] = f'inline; filename="{photo.uuid.hex}.{photo.extension}"'
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; sandbox"
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    return response
