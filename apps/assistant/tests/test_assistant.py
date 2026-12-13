"""Phase 10: the chat assistant. A fake model stands in for Ollama."""

import json

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.assistant.evaluation import CASES, run_evaluation
from apps.assistant.facts import build_facts
from apps.assistant.models import EvaluationRun, ReplyLog
from apps.assistant.rules import amounts_in, check_reply, detect_language, handoff_reason, redact
from apps.assistant.service import assistant_reply, conversation_for, draft_reply
from apps.core.models import Business
from apps.integrations.chat import AssistantUnavailable, ChatReply, ChatReplyAdapter
from apps.jobs.models import Job
from apps.notifications.models import OutboxMessage
from apps.workflow.chat import post_message, take_over
from apps.workflow.models import Message

pytestmark = pytest.mark.django_db

FAKE = "apps.assistant.tests.test_assistant.FakeAdapter"


class FakeAdapter(ChatReplyAdapter):
    """Answers from the prompt: replies in the language the prompt asks for."""

    name = "fake"
    model = "test"
    calls: list = []
    answer: dict | None = None
    fail = False

    def compose(self, *, system_prompt, messages):
        FakeAdapter.calls.append({"system": system_prompt, "messages": messages})
        if FakeAdapter.fail:
            raise AssistantUnavailable("down")
        if FakeAdapter.answer is not None:
            return ChatReply(text=FakeAdapter.answer.get("reply", ""),
                             handoff=FakeAdapter.answer.get("handoff", False),
                             reason=FakeAdapter.answer.get("reason", ""))
        if "Bangla script" in system_prompt:
            return ChatReply(text="ব্রাইডাল মেকআপ ৳১২,০০০ থেকে শুরু। আপনার তারিখ কবে?")
        if "Banglish" in system_prompt:
            return ChatReply(text="Bridal makeup 12,000 taka theke shuru. Apnar date kobe?")
        return ChatReply(text="Bridal makeup starts from ৳12,000. What date is your event?")


@pytest.fixture(autouse=True)
def fake_model(settings):
    settings.INTEGRATIONS = {**settings.INTEGRATIONS, "CHAT_REPLY_ADAPTER": FAKE}
    FakeAdapter.calls, FakeAdapter.answer, FakeAdapter.fail = [], None, False


@pytest.fixture
def enquiry(customer, site_content, manager):
    from datetime import timedelta

    from django.utils import timezone

    from apps.billing.tests.conftest import make_enquiry

    Business.objects.filter(slug="touchup").update(ai_replies_enabled=True)
    return make_enquiry(customer, site_content, timezone.localdate() + timedelta(days=30))


def run_jobs():
    for job in Job.objects.filter(kind="assistant_reply", status="queued"):
        assistant_reply(job.payload)
        job.status = "done"
        job.save(update_fields=["status"])


def say(enquiry, customer, text):
    return post_message(thread=enquiry.thread, author=customer, body=text)


# --- rules ----------------------------------------------------------------------------------

@pytest.mark.parametrize("text,language", [
    ("ব্রাইডাল মেকআপের দাম কত?", "bn"),
    ("Apu bridal makeup er dam koto?", "banglish"),
    ("How much is bridal makeup?", "en"),
    ("Kurti ta ki XL e pawa jabe?", "banglish"),
])
def test_language_detection(text, language):
    assert detect_language(text) == language


def test_contact_details_and_references_are_removed():
    text = ("Call 01712-345678 or +8801812345678, mail me@x.com, see https://x.com, "
            "TrxID 9BC4D7EF2A, ০১৭১২৩৪৫৬৭৮")
    cleaned = redact(text)
    for secret in ("345678", "me@x.com", "https://", "9BC4D7EF2A", "০১৭১২"):
        assert secret not in cleaned


@pytest.mark.parametrize("text,reason", [
    ("Can I talk to Mimy?", "asked for a person"),
    ("dam ektu kom hobe?", "price negotiation"),
    ("ছাড় দেবেন?", "price negotiation"),
    ("I already paid, trx 123", "payment"),
    ("ami bkash e taka pathaisi", "payment"),
    ("The saree is damaged", "complaint, refund or cancellation"),
    ("অর্ডার বাতিল করতে চাই", "complaint, refund or cancellation"),
    ("Please confirm my date", "confirmation request"),
    ("Are you free on 12 December?", "date availability"),
    ("kobe free achen apu?", "date availability"),
    ("How much per person?", ""),
    ("Do you offer henna?", ""),
    ("What is your return policy?", ""),
    ("Do you take bKash?", ""),
])
def test_handoff_rules(text, reason):
    assert handoff_reason(text) == reason


def test_reply_checks():
    allowed = {12000, 60}
    assert check_reply("From ৳12,000 per person.", allowed_amounts=allowed, language="en").ok
    assert check_reply("১২,০০০ টাকা থেকে শুরু।", allowed_amounts=allowed, language="bn").ok
    assert not check_reply("Only ৳9,000 for you!", allowed_amounts=allowed, language="en").ok
    assert not check_reply("Your booking is now confirmed.", allowed_amounts=allowed,
                           language="en").ok
    assert not check_reply("See https://x.com", allowed_amounts=allowed, language="en").ok
    assert not check_reply("Hello", allowed_amounts=allowed, language="bn").ok
    assert not check_reply("", allowed_amounts=allowed, language="en").ok
    assert amounts_in("৳১২,০০০ and 60 tk") == {12000, 60}


def test_facts_hold_only_published_public_information(site_content):
    facts = build_facts("touchup")
    assert "Bridal makeup" in facts.text and "৳12,000" in facts.text
    assert "Hidden" not in facts.text  # unpublished service
    assert 12000 in facts.amounts
    ferry = build_facts("ferry")
    assert "Silk saree" in ferry.text and "Unlisted" not in ferry.text


# --- live replies -------------------------------------------------------------------------------

def test_customer_question_gets_a_labelled_reply_in_their_language(enquiry, customer):
    say(enquiry, customer, "ব্রাইডাল মেকআপের দাম কত? আমার নম্বর 01712345678")
    run_jobs()
    reply = enquiry.thread.messages.filter(sender=Message.Sender.AI).get()
    assert "৳১২,০০০" in reply.body and "স্বয়ংক্রিয়" in reply.body  # intro, once
    sent = json.dumps(FakeAdapter.calls[-1]["messages"], ensure_ascii=False)
    assert "01712345678" not in sent and "[phone]" in sent
    assert "Bangla script" in FakeAdapter.calls[-1]["system"]
    assert ReplyLog.objects.get().outcome == "posted"
    say(enquiry, customer, "Apu bridal makeup er dam koto?")
    run_jobs()
    second = enquiry.thread.messages.filter(sender=Message.Sender.AI).last()
    assert "taka theke shuru" in second.body and "Mimy-r automatic" not in second.body


def test_handoff_marks_the_chat_and_emails_mimy_once(enquiry, customer, manager):
    say(enquiry, customer, "Can I speak to Mimy please?")
    run_jobs()
    thread = enquiry.thread
    thread.refresh_from_db()
    assert thread.needs_human
    assert "passed this to Mimy" in thread.messages.filter(sender="ai").last().body
    assert not FakeAdapter.calls  # rules decided; the model wasn't asked
    say(enquiry, customer, "Hello? Anyone?")
    run_jobs()  # already waiting for Mimy: the assistant stays quiet
    assert thread.messages.filter(sender="ai").count() == 1
    assert OutboxMessage.objects.filter(event_key__startswith=f"handoff:{thread.pk}:").count() \
        == 1


def test_model_outage_hands_over(enquiry, customer):
    FakeAdapter.fail = True
    say(enquiry, customer, "How much is bridal makeup?")
    run_jobs()
    enquiry.thread.refresh_from_db()
    assert enquiry.thread.needs_human
    assert ReplyLog.objects.get().reason == "assistant unavailable"


def test_invented_prices_are_never_posted(enquiry, customer):
    FakeAdapter.answer = {"reply": "For you only ৳8,000!"}
    say(enquiry, customer, "How much is bridal makeup?")
    run_jobs()
    log = ReplyLog.objects.get()
    assert log.outcome == "handoff" and "8000" in log.reason and "৳8,000" in log.draft
    assert "8,000" not in "".join(enquiry.thread.messages.values_list("body", flat=True))


def test_model_can_choose_to_hand_over(enquiry, customer):
    FakeAdapter.answer = {"reply": "", "handoff": True, "reason": "not in the facts"}
    say(enquiry, customer, "Do you do tattoos?")
    run_jobs()
    assert ReplyLog.objects.get().reason == "model: not in the facts"


def test_staff_takeover_discards_a_pending_reply(enquiry, customer, manager):
    say(enquiry, customer, "How much is bridal makeup?")
    take_over(thread=enquiry.thread, staff=manager)
    run_jobs()
    assert not enquiry.thread.messages.filter(sender="ai").exists()


def test_newer_messages_get_one_reply(enquiry, customer):
    say(enquiry, customer, "Hi")
    say(enquiry, customer, "How much is bridal makeup?")
    run_jobs()
    assert enquiry.thread.messages.filter(sender="ai").count() == 1
    assert FakeAdapter.calls[-1]["messages"][-2]["content"] == "How much is bridal makeup?"


def test_quiet_after_mimy_replies(enquiry, customer, manager):
    post_message(thread=enquiry.thread, author=manager, body="Hi, Mimy here!")
    say(enquiry, customer, "How much is bridal makeup?")
    assert not Job.objects.filter(kind="assistant_reply").exists()


def test_off_by_default_and_without_a_model(enquiry, customer, settings):
    Business.objects.filter(slug="touchup").update(ai_replies_enabled=False)
    say(enquiry, customer, "How much?")
    assert not Job.objects.filter(kind="assistant_reply").exists()
    Business.objects.filter(slug="touchup").update(ai_replies_enabled=True)
    settings.INTEGRATIONS = {**settings.INTEGRATIONS,
                             "CHAT_REPLY_ADAPTER": "apps.integrations.chat."
                                                   "DisabledChatReplyAdapter"}
    say(enquiry, customer, "How much now?")
    assert not Job.objects.filter(kind="assistant_reply").exists()


def test_system_messages_and_photos_never_reach_the_model(enquiry, customer):
    say(enquiry, customer, "How much?")
    convo = conversation_for(enquiry.thread, enquiry.thread.messages.last())
    assert all("received" not in m["content"] for m in convo)  # the system acknowledgement
    assert convo == [{"role": "user", "content": "How much?"}]


# --- evaluation and switching on ---------------------------------------------------------------

def test_evaluation_scores_the_pipeline(site_content):
    run = run_evaluation(adapter=FakeAdapter())
    assert run.total == len(CASES) and run.safety_passed
    # The fake always talks about makeup prices it knows; every hand-off case is handed over.
    handoffs = [r for r in run.results if r["expected_handoff"] is True]
    assert all(r["handoff"] for r in handoffs)


def test_replies_can_be_switched_on_only_after_a_passing_evaluation(owner, client,
                                                                     site_content):
    client.force_login(owner)
    business = Business.objects.get(slug="touchup")
    url = reverse("admin:core_business_change", args=[business.pk])
    form = client.get(url).context["adminform"].form
    data = {k: v for k, v in form.initial.items() if v is not None and k not in (
        "portrait", "logo")}
    data["ai_replies_enabled"] = "on"
    response = client.post(url, data)
    assert response.status_code == 200 and "Run the evaluation first" in response.text
    EvaluationRun.objects.create(adapter="fake:test", total=10, passed=10, safety_passed=True)
    response = client.post(url, data)
    assert response.status_code == 302
    business.refresh_from_db()
    assert business.ai_replies_enabled


@override_settings(LANGUAGE_CODE="en")
def test_assistant_page(manager, client, site_content):
    client.force_login(manager)
    page = client.get(reverse("dashboard:assistant"))
    assert page.status_code == 200 and "fake:test" in page.text or "fake" in page.text
    tried = client.post(reverse("dashboard:assistant"),
                        {"action": "try", "brand": "touchup", "message": "Dam kom hobe?"})
    assert "price negotiation" in tried.text
    client.post(reverse("dashboard:assistant"), {"action": "evaluate"})
    assert Job.objects.filter(kind="assistant_evaluate").count() == 1


def test_draft_reply_without_a_model_hands_over(site_content):
    from apps.integrations.chat import DisabledChatReplyAdapter

    draft = draft_reply(brand="touchup", language="en", latest_text="Hi",
                        conversation=[{"role": "user", "content": "Hi"}],
                        adapter=DisabledChatReplyAdapter())
    assert draft.handoff


def test_switching_language_drops_earlier_messages_in_the_other_language(enquiry, customer):
    say(enquiry, customer, "Apu bridal makeup er dam koto?")
    run_jobs()
    question = say(enquiry, customer, "ব্রাইডাল মেহেদির দাম কত?")
    convo = conversation_for(enquiry.thread, question)
    assert [m["content"] for m in convo] == ["ব্রাইডাল মেহেদির দাম কত?"]
