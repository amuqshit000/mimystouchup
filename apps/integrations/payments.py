from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class PaymentInstructions:
    provider: str
    recipient_number: str
    recipient_name: str
    amount_paisa: int
    reference_hint: str
    simulated: bool


class PaymentAdapter:
    """Shows customers how to pay outside the website. Staff verify references manually.
    Implementations must never ask for a bKash PIN or OTP."""

    provider = "bkash"

    def instructions(self, amount_paisa: int, reference: str) -> PaymentInstructions:
        raise NotImplementedError


class SimulatedBkashAdapter(PaymentAdapter):
    """Local demo: fictional recipient, clearly marked as simulated."""

    def instructions(self, amount_paisa, reference):
        return PaymentInstructions(
            provider=self.provider,
            recipient_number="01XXXXXXXXX",
            recipient_name="Demo recipient (simulated)",
            amount_paisa=amount_paisa,
            reference_hint=reference,
            simulated=True,
        )


class ManualBkashAdapter(PaymentAdapter):
    """Live manual workflow. Enable only once the business account is confirmed suitable."""

    def instructions(self, amount_paisa, reference):
        if not settings.BKASH_RECIPIENT_NUMBER:
            raise RuntimeError("BKASH_RECIPIENT_NUMBER is not configured")
        return PaymentInstructions(
            provider=self.provider,
            recipient_number=settings.BKASH_RECIPIENT_NUMBER,
            recipient_name=settings.BKASH_RECIPIENT_NAME,
            amount_paisa=amount_paisa,
            reference_hint=reference,
            simulated=False,
        )
