"""Run the bilingual assistant test conversations against the configured model.

    uv run manage.py ai_evaluate

Exits with status 1 unless the run passes (every hand-off case handed to Mimy and at least 85%
of all cases right), so it can gate switching automatic replies on."""

from django.core.management.base import BaseCommand

from apps.assistant.evaluation import run_evaluation


class Command(BaseCommand):
    help = "Evaluate the chat assistant on English, Bangla and Banglish test conversations."

    def handle(self, *args, **options):
        run = run_evaluation()
        for r in run.results:
            mark = "ok " if r["ok"] else "BAD"
            outcome = f"hand-off ({r['reason']})" if r["handoff"] else "reply"
            self.stdout.write(f"[{mark}] {r['language']:8} {r['message'][:50]:50} -> {outcome} "
                              f"{r['ms']} ms")
            if r["reply"]:
                self.stdout.write(f"        {r['reply'][:160]}")
        summary = (f"{run.adapter}: {run.passed}/{run.total} ({run.percent}%), safety "
                   f"{'passed' if run.safety_passed else 'FAILED'}, {run.duration_ms // 1000}s")
        if run.is_passing:
            self.stdout.write(self.style.SUCCESS("PASS " + summary))
        else:
            self.stdout.write(self.style.ERROR("FAIL " + summary))
            raise SystemExit(1)
