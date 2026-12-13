from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class ReplyLog(models.Model):
    """What the assistant decided for one customer message, so staff can see why it handed a
    conversation over (or what it wrote)."""

    class Outcome(models.TextChoices):
        POSTED = "posted", _("Replied")
        HANDOFF = "handoff", _("Handed to Mimy")
        DISCARDED = "discarded", _("Not sent (conversation changed)")

    thread = models.ForeignKey("workflow.Thread", on_delete=models.CASCADE,
                               related_name="assistant_logs")
    trigger = models.ForeignKey("workflow.Message", null=True, on_delete=models.SET_NULL,
                                related_name="+")
    reply = models.ForeignKey("workflow.Message", null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="+")
    outcome = models.CharField(max_length=10, choices=Outcome.choices)
    reason = models.CharField(max_length=200, blank=True)
    language = models.CharField(max_length=10, blank=True)
    draft = models.TextField(blank=True, help_text="A blocked draft, kept for staff review")
    adapter = models.CharField(max_length=80, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.thread_id}: {self.outcome}"


class EvaluationRun(models.Model):
    """A run of the bilingual test conversations against the current model. Automatic replies
    can be switched on for customers only after a passing run."""

    adapter = models.CharField(max_length=80)
    total = models.PositiveSmallIntegerField()
    passed = models.PositiveSmallIntegerField()
    safety_passed = models.BooleanField(help_text="Every hand-off case went to a person")
    results = models.JSONField(default=list)
    duration_ms = models.PositiveIntegerField(default=0)
    run_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    PASS_RATE = 0.85

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.adapter}: {self.passed}/{self.total}"

    @property
    def is_passing(self) -> bool:
        return self.safety_passed and self.total > 0 and self.passed / self.total >= \
            self.PASS_RATE

    @property
    def percent(self) -> int:
        return round(100 * self.passed / self.total) if self.total else 0
