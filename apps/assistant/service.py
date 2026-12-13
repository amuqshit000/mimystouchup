"""Automatic first replies in customer chats.

A customer message schedules a job (after a short pause, so several quick messages get one
reply). The worker then:

1. stops if the conversation changed: Mimy took over, someone replied, or a newer message came;
2. hands over to Mimy straight away for anything a person must answer (asking for Mimy,
   negotiating, payments, complaints, confirmations), or when the model is unavailable or unsure;
3. otherwise drafts a reply from approved public facts and the last few messages (contact
   details, links and payment references removed), checks it, and posts it labelled as an
   automatic reply. A draft that quotes an unknown price or makes a commitment is not posted.

A hand-off marks the chat "needs a person", tells the customer, and emails Mimy once per
unresolved hand-off. The assistant stays quiet until Mimy replies or releases the chat.
"""

import time
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.core.money import localize_digits
from apps.integrations import chat_reply_adapter
from apps.integrations.chat import AssistantUnavailable
from apps.jobs.queue import enqueue, handler
from apps.notifications.outbox import queue_email, staff_recipients
from apps.workflow.models import Message, Thread

from .facts import build_facts
from .models import ReplyLog
from .rules import check_reply, detect_language, handoff_reason, redact

REPLY_DELAY = timedelta(seconds=8)
# After Mimy writes in a chat, the assistant stays out of it for a while.
QUIET_AFTER_STAFF = timedelta(hours=12)
HISTORY = 8
MAX_REPLIES_PER_HOUR = 8


@dataclass(frozen=True)
class Draft:
    text: str = ""
    handoff: bool = False
    reason: str = ""
    blocked_text: str = ""
    duration_ms: int = 0


# --- when the assistant may answer ----------------------------------------------------------

def assistant_available(thread: Thread) -> bool:
    adapter = chat_reply_adapter()
    request = thread.request
    if not (adapter.enabled and request.business.ai_replies_enabled
            and not (thread.ai_paused or thread.staff_owner_id or thread.needs_human)
            and request.is_open):
        return False
    return not thread.messages.filter(
        sender=Message.Sender.STAFF,
        created_at__gte=timezone.now() - QUIET_AFTER_STAFF).exists()


def schedule_reply(thread: Thread, message: Message) -> None:
    """Called in the transaction that saved a customer message."""
    if message.sender != Message.Sender.CUSTOMER or not assistant_available(thread):
        return
    enqueue("assistant_reply", {"thread_id": thread.pk, "message_id": message.pk,
                                "revision": thread.revision},
            dedupe_key=f"assistant-reply:{message.pk}",
            run_after=timezone.now() + REPLY_DELAY, max_attempts=1)


# --- drafting ---------------------------------------------------------------------------------

LANGUAGE_RULES = {
    "bn": "Write the reply in Bangla script (বাংলা). Use Bangla digits for numbers.",
    "banglish": "The customer writes Bangla in English letters (Banglish). Reply the same way, "
                "in Banglish, simply and warmly.",
    "en": "Write the reply in simple, warm English.",
}


def system_prompt(facts: str, language: str, brand: str) -> str:
    business = "Ferry, Mimy's boutique" if brand == "ferry" else "Mimy's Touchup"
    return f"""You are the automatic assistant in the private website chat of {business} in
Mymensingh, Bangladesh. Mimy runs the business. Your reply is shown to the customer labelled
"Automatic reply".

Rules:
- Use ONLY the FACTS below. Never invent services, products, prices, dates, availability or
  policies. Prices are starting prices unless the facts say otherwise.
- You cannot book, confirm dates, change or negotiate prices, give discounts, approve travel,
  check payments, or promise anything. Only Mimy can. If the customer needs any of that, or you
  are unsure, or the question isn't covered by the facts, set handoff to true.
- Match what the customer asks to the facts by meaning, in any language or spelling (e.g.
  "hair styling", "chul bandha", "চুল বাঁধা" mean the hairstyling services; "mehedi" is henna;
  "shari" is saree). If several services fit, give each one's starting price.
- Help with simple questions, recommend suitable services or products from the facts, and ask
  for missing details (for bookings: date, start time, services, number of people, studio or
  venue area; for clothes: size, colour, delivery area).
- Never ask for or repeat phone numbers, addresses, payment PINs, codes or transaction IDs.
- Keep it short: at most 4 sentences. No links. No markdown.
- {LANGUAGE_RULES.get(language, LANGUAGE_RULES["en"])}

Answer with JSON: {{"reply": "...", "handoff": true|false, "reason": "short reason if handing
off"}}. When handoff is true, "reply" can be empty.

FACTS:
{facts}"""


def draft_reply(*, brand: str, language: str, conversation: list[dict],
                latest_text: str, adapter=None) -> Draft:
    """The decision pipeline shared by live replies, the staff preview and the evaluation."""
    started = time.monotonic()

    def done(**kwargs) -> Draft:
        return Draft(duration_ms=int((time.monotonic() - started) * 1000), **kwargs)

    reason = handoff_reason(latest_text)
    if reason:
        return done(handoff=True, reason=reason)
    adapter = adapter or chat_reply_adapter()
    if not adapter.enabled:
        return done(handoff=True, reason="automatic replies are off")
    facts = build_facts(brand)
    try:
        # Repeat the language rule after the conversation: models tend to copy the style of
        # earlier messages instead of the customer's latest one.
        reminder = {"role": "system", "content": "Reply to the customer's latest message. "
                    + LANGUAGE_RULES.get(language, LANGUAGE_RULES["en"])}
        reply = adapter.compose(system_prompt=system_prompt(facts.text, language, brand),
                                messages=[*conversation, reminder])
    except AssistantUnavailable:
        return done(handoff=True, reason="assistant unavailable")
    if reply.handoff:
        return done(handoff=True, reason=f"model: {reply.reason or 'unsure'}"[:200])
    check = check_reply(reply.text, allowed_amounts=facts.amounts,
                        language=language)
    if not check.ok:
        return done(handoff=True, reason=check.reason[:200], blocked_text=reply.text)
    text = reply.text
    if detect_language(text) == "bn":  # models sometimes mix Latin digits into Bangla
        text = localize_digits(text, "bn")
    return done(text=text)


def conversation_for(thread: Thread, upto: Message) -> list[dict]:
    """The last few customer / staff / assistant messages, redacted. Updates and photos are
    left out."""
    recent = list(thread.messages.filter(pk__lte=upto.pk)
                  .exclude(sender=Message.Sender.SYSTEM).order_by("-pk")[:HISTORY])
    # If the customer switched language, earlier messages in another language would pull the
    # model back to it: keep only the ones written like the latest message.
    language = detect_language(upto.body)
    messages = []
    for message in reversed(recent):
        body = redact(message.body)[:1500]
        if not body:
            continue
        if message.pk != upto.pk and detect_language(body, default=language) != language:
            continue
        if message.sender == Message.Sender.CUSTOMER:
            messages.append({"role": "user", "content": body})
        else:
            prefix = "Mimy: " if message.sender == Message.Sender.STAFF else ""
            messages.append({"role": "assistant", "content": prefix + body})
    return messages


# --- posting ------------------------------------------------------------------------------------

def _texts(language: str) -> dict:
    if language == "banglish":
        return {
            "intro": "(Ami Mimy-r automatic assistant. Jekono shomoy Mimy-ke chaile bolben.)",
            "handoff": "Dhonnobad! Ami Mimy-ke janiye diyechi, uni nijei ekhane uttor diben.",
        }
    with override("bn" if language == "bn" else "en"):
        return {
            "intro": _("(I'm Mimy's automatic assistant. Ask for Mimy any time.)"),
            "handoff": _("Thank you! I've passed this to Mimy and she'll reply here herself."),
        }


def _still_current(thread: Thread, trigger: Message, revision: int) -> bool:
    if thread.revision != revision or not assistant_available(thread):
        return False
    newer = thread.messages.filter(pk__gt=trigger.pk).exclude(sender=Message.Sender.SYSTEM)
    return not newer.exists()


def hand_off(thread: Thread, *, reason: str, language: str, trigger: Message | None) -> Message:
    """Mark the chat for a person, tell the customer, email Mimy once (caller holds the lock)."""
    already = thread.needs_human
    message = Message.objects.create(thread=thread, sender=Message.Sender.AI,
                                     body=_texts(language)["handoff"])
    Thread.objects.filter(pk=thread.pk).update(needs_human=True,
                                               last_message_at=message.created_at)
    if not already:
        request = thread.request
        for staff in staff_recipients():
            queue_email(f"handoff:{thread.pk}:{trigger.pk if trigger else message.pk}", staff,
                        "staff_request_update", {
                            "reference": request.reference, "event": "handoff",
                            "reason": reason, "customer_name": request.customer.get_full_name(),
                            "action_url": request.get_staff_url() + "#chat"})
    return message


@handler("assistant_reply")
def assistant_reply(payload) -> None:
    thread = (Thread.objects.select_related("request", "request__business",
                                            "request__customer")
              .filter(pk=payload["thread_id"]).first())
    trigger = Message.objects.filter(pk=payload["message_id"]).first()
    if thread is None or trigger is None or not _still_current(thread, trigger,
                                                              payload["revision"]):
        return
    request = thread.request
    language = detect_language(trigger.body, default=request.language)
    recent_ai = thread.messages.filter(sender=Message.Sender.AI,
                                       created_at__gte=timezone.now() - timedelta(hours=1))
    if recent_ai.count() >= MAX_REPLIES_PER_HOUR:
        draft = Draft(handoff=True, reason="many automatic replies in a short time")
    else:
        draft = draft_reply(brand=request.business.slug, language=language,
                            conversation=conversation_for(thread, trigger),
                            latest_text=trigger.body)
    adapter = chat_reply_adapter()
    adapter_name = f"{adapter.name}:{getattr(adapter, 'model', '')}".rstrip(":")[:80]
    with transaction.atomic():
        thread = Thread.objects.select_for_update().select_related(
            "request", "request__business").get(pk=thread.pk)
        log = ReplyLog(thread=thread, trigger=trigger, language=language,
                       adapter=adapter_name, duration_ms=draft.duration_ms,
                       draft=draft.blocked_text[:2000])
        if not _still_current(thread, trigger, payload["revision"]):
            log.outcome, log.reason = ReplyLog.Outcome.DISCARDED, "conversation changed"
        elif draft.handoff:
            log.outcome, log.reason = ReplyLog.Outcome.HANDOFF, draft.reason
            log.reply = hand_off(thread, reason=draft.reason, language=language,
                                 trigger=trigger)
        else:
            first = not thread.messages.filter(sender=Message.Sender.AI).exists()
            body = draft.text + ("\n\n" + _texts(language)["intro"] if first else "")
            log.reply = Message.objects.create(thread=thread, sender=Message.Sender.AI,
                                               body=body)
            Thread.objects.filter(pk=thread.pk).update(last_message_at=log.reply.created_at)
            log.outcome = ReplyLog.Outcome.POSTED
        log.save()
