"""Email provider interface and simulated sender."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.db.base import utcnow


@dataclass
class EmailMessage:
    to: str
    subject: str
    body: str
    ticket_code: str = ""
    customer_code: str = ""


@dataclass
class SendResult:
    success: bool
    provider: str
    message_id: str
    sent_at: str
    detail: str = ""


class EmailProvider(Protocol):
    def send(self, message: EmailMessage) -> SendResult:
        ...


class SimulatedEmailProvider:
    """Draft-only MVP sender: records a simulated delivery, never sends real mail."""

    provider = "simulated"

    def send(self, message: EmailMessage) -> SendResult:
        message_id = f"sim-{utcnow().strftime('%Y%m%d%H%M%S%f')}"
        return SendResult(
            success=True,
            provider=self.provider,
            message_id=message_id,
            sent_at=utcnow().isoformat(),
            detail=f"Simulated delivery to {message.to} (no real email sent).",
        )


def get_email_provider() -> EmailProvider:
    return SimulatedEmailProvider()
