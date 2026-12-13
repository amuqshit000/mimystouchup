"""The assistant page: is the local model running, try a message, evaluation results and the
latest decisions in real chats. Staff only."""

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.permissions import staff_required
from apps.assistant.models import EvaluationRun, ReplyLog
from apps.assistant.rules import detect_language
from apps.assistant.service import draft_reply
from apps.core.models import Business
from apps.integrations import chat_reply_adapter
from apps.jobs.models import Job
from apps.jobs.queue import enqueue

from .views import SECTIONS


class TryForm(forms.Form):
    brand = forms.ChoiceField(label=gettext_lazy("Brand"), choices=Business.Slug.choices)
    message = forms.CharField(label=gettext_lazy("Customer message"), max_length=1000,
                              widget=forms.Textarea(attrs={"rows": 3}),
                              help_text=gettext_lazy("English, Bangla or Banglish. Nothing is "
                                                     "sent to a customer."))


@staff_required
def assistant(request):
    adapter = chat_reply_adapter()
    form, trial = TryForm(initial={"brand": "touchup"}), None
    if request.method == "POST":
        if request.POST.get("action") == "evaluate":
            if Job.objects.filter(kind="assistant_evaluate",
                                  status__in=["queued", "running"]).exists():
                messages.info(request, _("An evaluation is already running."))
            else:
                enqueue("assistant_evaluate", {"user_id": request.user.pk})
                messages.success(request, _("Evaluation started. It runs in the background "
                                            "and takes a few minutes; refresh this page to see "
                                            "the result."))
            return redirect("dashboard:assistant")
        form = TryForm(request.POST)
        if form.is_valid():
            text = form.cleaned_data["message"]
            language = detect_language(text)
            draft = draft_reply(brand=form.cleaned_data["brand"], language=language,
                                conversation=[{"role": "user", "content": text}],
                                latest_text=text, adapter=adapter)
            trial = {"language": language, "draft": draft}
    return render(request, "dashboard/assistant.html", {
        "sections": SECTIONS, "status": adapter.status(), "form": form, "trial": trial,
        "brands": Business.objects.all(), "run": EvaluationRun.objects.first(),
        "evaluating": Job.objects.filter(kind="assistant_evaluate",
                                         status__in=["queued", "running"]).exists(),
        "logs": ReplyLog.objects.select_related("thread__request")[:20],
    })
