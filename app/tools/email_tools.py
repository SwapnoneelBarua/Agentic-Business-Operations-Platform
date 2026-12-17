"""Email drafting tool and templates."""

from __future__ import annotations

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ToolExecutionError
from app.db.repositories import CustomerRepository, TicketRepository


class DraftEmailInput(BaseModel):
    ticket_code: str = Field(description="Ticket code the follow-up refers to")
    customer_code: str | None = Field(default=None, description="Expected customer code")
    tone: str = Field(default="professional", max_length=40)


class DraftEmailTool:
    name = "draft_email"
    description = (
        "Generate a customer follow-up email draft using verified ticket and customer data. "
        "Drafts are saved only and require human approval before simulated sending."
    )
    input_model = DraftEmailInput

    def __init__(self, db: Session) -> None:
        self.tickets = TicketRepository(db)
        self.customers = CustomerRepository(db)

    def run(self, params: DraftEmailInput) -> dict:
        ticket = self.tickets.get_by_code(params.ticket_code)
        if ticket is None:
            raise NotFoundError(f"Ticket not found: {params.ticket_code}")
        customer = ticket.customer
        if customer is None:
            raise ToolExecutionError(f"Ticket {ticket.ticket_code} has no customer record.")
        if params.customer_code and params.customer_code != customer.customer_code:
            raise ToolExecutionError(
                f"Ticket {ticket.ticket_code} belongs to {customer.customer_code}, "
                f"not {params.customer_code}."
            )
        subject = f"Update on your support ticket {ticket.ticket_code}: {ticket.subject}"
        body = (
            f"Dear {customer.name},\n\n"
            f"Thank you for contacting support. We are writing about ticket "
            f"{ticket.ticket_code} ({ticket.subject}), which is currently marked as "
            f"{ticket.status.replace('_', ' ')} with {ticket.priority} priority.\n\n"
            f"Our team is reviewing this issue under the '{ticket.category}' category. "
            f"We will share the next update as soon as our review is complete.\n\n"
            f"If you have additional details that could help us, please reply to this email.\n\n"
            f"Kind regards,\n"
            f"Customer Support Team\n"
        )
        return {
            "status": "draft",
            "ticket_code": ticket.ticket_code,
            "customer_code": customer.customer_code,
            "to": customer.email,
            "recipient_name": customer.name,
            "subject": subject,
            "body": body,
            "tone": params.tone,
        }
