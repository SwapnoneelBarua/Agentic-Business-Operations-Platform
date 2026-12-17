"""Email integrations."""

from app.integrations.email.provider import (
    EmailMessage,
    EmailProvider,
    SendResult,
    SimulatedEmailProvider,
    get_email_provider,
)

__all__ = [
    "EmailMessage",
    "EmailProvider",
    "SendResult",
    "SimulatedEmailProvider",
    "get_email_provider",
]
