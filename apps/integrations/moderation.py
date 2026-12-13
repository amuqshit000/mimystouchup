from dataclasses import dataclass
from enum import StrEnum


class Verdict(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    HOLD = "hold"  # uncertain or scanner unavailable: keep private until staff review


@dataclass(frozen=True)
class ModerationResult:
    verdict: Verdict
    score: float | None = None
    reason: str = ""


class ModerationAdapter:
    """Classifies an already validated and re-encoded image (bytes). Raise on failure: the
    worker then holds the photo privately for staff review (scanner outage)."""

    def classify(self, data: bytes) -> ModerationResult:
        raise NotImplementedError


class HoldForReviewAdapter(ModerationAdapter):
    """Default: no scanner configured, so every image waits for staff review."""

    def classify(self, data):
        return ModerationResult(Verdict.HOLD, reason="no scanner configured")


class ApproveAllAdapter(ModerationAdapter):
    """Tests and seeded demos only."""

    def classify(self, data):
        return ModerationResult(Verdict.APPROVED, reason="test adapter")
