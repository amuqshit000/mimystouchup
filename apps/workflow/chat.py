"""Private conversations: posting, read state, unread counts, staff takeover, notifications."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.notifications.outbox import coalesce_window, queue_email, skip_check, staff_recipients

from .models import Message, RequestStatus, Thread, ThreadReadState
from .photos import store_photo
from .services import add_system_message, lock_request, transition

# Wait a little before emailing about a new message, so a reply read straight away in the
# open chat never triggers an email at all.
EMAIL_DELAY = timedelta(minutes=3)


@skip_check("read")
def _already_read(thread_id: int, user_id: int, message_id: int) -> bool:
    return ThreadReadState.objects.filter(thread_id=thread_id, user_id=user_id,
                                          last_read_message_id__gte=message_id).exists()


def mark_read(thread: Thread, user) -> None:
    last_id = thread.messages.order_by("-pk").values_list("pk", flat=True).first() or 0
    state, created = ThreadReadState.objects.get_or_create(
        thread=thread, user=user, defaults={"last_read_message_id": last_id})
    if not created and state.last_read_message_id < last_id:
        ThreadReadState.objects.filter(pk=state.pk, last_read_message_id__lt=last_id).update(
            last_read_message_id=last_id)


def _last_read_subquery(user):
    return Coalesce(Subquery(ThreadReadState.objects.filter(
        thread=OuterRef("pk"), user=user).values("last_read_message_id")[:1]), 0)


def threads_with_unread(qs, user):
    """Annotate threads with `unread` = messages from others after the user's read point."""
    if user.is_business_staff:
        from_others = Q(messages__sender=Message.Sender.CUSTOMER)
    else:
        from_others = ~Q(messages__sender=Message.Sender.CUSTOMER)
    return qs.annotate(last_read=_last_read_subquery(user)).annotate(
        unread=Count("messages", filter=from_others & Q(messages__pk__gt=F("last_read"))))


def unread_total(user) -> int:
    if not user.is_authenticated:
        return 0
    qs = Thread.objects.all() if user.is_business_staff else Thread.objects.filter(
        request__customer=user)
    return sum(t.unread for t in threads_with_unread(qs, user).filter(unread__gt=0))


def post_message(*, thread: Thread, author, body: str, processed_photos=()) -> Message:
    """Customer or staff message (with optional photos), notifications and status nudge."""
    is_staff = author.is_business_staff and author != thread.request.customer
    sender = Message.Sender.STAFF if is_staff else Message.Sender.CUSTOMER
    with transaction.atomic():
        thread = Thread.objects.select_for_update().select_related(
            "request", "request__customer").get(pk=thread.pk)
        request = thread.request
        message = Message.objects.create(thread=thread, sender=sender, author=author,
                                         body=body.strip())
        for processed in processed_photos:
            store_photo(request=request, processed=processed, uploaded_by=author,
                        purpose="chat", message=message)
        thread.last_message_at = message.created_at
        if is_staff:
            thread.needs_human = False
        thread.save(update_fields=["last_message_at", "needs_human"])
        mark_read(thread, author)
        if not is_staff:
            from apps.assistant.service import schedule_reply

            schedule_reply(thread, message)

        if is_staff and request.status == RequestStatus.RECEIVED:
            locked = lock_request(pk=request.pk)
            if locked.status == RequestStatus.RECEIVED:
                transition(locked, RequestStatus.DISCUSSING, actor=author, note="staff replied")

        window = coalesce_window(settings.CHAT_EMAIL_COALESCE_MINUTES)
        context = {"reference": request.reference}
        available_at = timezone.now() + EMAIL_DELAY
        if is_staff:
            customer = request.customer
            with override(request.language):
                sender_name = _("Mimy")
            queue_email(f"chat:{thread.pk}:customer:{window}", customer, "chat_unread",
                        {**context, "sender_name": sender_name,
                         "action_url": _thread_url(request, customer)},
                        available_at=available_at,
                        skip_if={"read": {"thread_id": thread.pk, "user_id": customer.pk,
                                          "message_id": message.pk}})
        else:
            for staff in staff_recipients():
                queue_email(f"chat:{thread.pk}:staff:{window}", staff, "chat_unread",
                            {**context, "sender_name": author.get_full_name(),
                             "action_url": _thread_url(request, staff)},
                            available_at=available_at,
                            skip_if={"read": {"thread_id": thread.pk, "user_id": staff.pk,
                                              "message_id": message.pk}})
    return message


def _thread_url(request, user) -> str:
    from django.urls import reverse
    from django.utils.translation import override as lang_override

    if user.is_business_staff and user != request.customer:
        return reverse("dashboard:request_detail", args=[request.reference]) + "#chat"
    from apps.notifications.outbox import user_language

    with lang_override(user_language(user)):
        return reverse("account:thread", args=[request.reference])


def take_over(*, thread: Thread, staff) -> None:
    """Staff owns the thread: automatic replies pause and any in-flight reply is discarded
    (the revision bump makes queued AI jobs stale)."""
    with transaction.atomic():
        thread = Thread.objects.select_for_update().select_related("request").get(pk=thread.pk)
        Thread.objects.filter(pk=thread.pk).update(
            staff_owner=staff, ai_paused=True, needs_human=False, revision=F("revision") + 1)
        with override(thread.request.language):
            add_system_message(thread, _("Mimy has joined the conversation."))


def release(*, thread: Thread) -> None:
    with transaction.atomic():
        Thread.objects.select_for_update().filter(pk=thread.pk).update(
            staff_owner=None, ai_paused=False, revision=F("revision") + 1)
