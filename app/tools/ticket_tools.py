"""Ticket tools exposed to agents."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ToolExecutionError
from app.db.models import Ticket
from app.db.repositories import TicketRepository


def serialize_ticket(ticket: Ticket, *, include_customer: bool = False) -> dict:
    data = {
        "id": ticket.id,
        "ticket_code": ticket.ticket_code,
        "customer_id": ticket.customer_id,
        "subject": ticket.subject,
        "description": ticket.description,
        "priority": ticket.priority,
        "status": ticket.status,
        "category": ticket.category,
        "assignee": ticket.assignee,
        "created_at": ticket.created_at.isoformat(),
        "updated_at": ticket.updated_at.isoformat(),
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
        "resolution_summary": ticket.resolution_summary,
    }
    if include_customer and ticket.customer is not None:
        data["customer"] = serialize_customer(ticket.customer)
    return data


def serialize_customer(customer) -> dict:
    return {
        "id": customer.id,
        "customer_code": customer.customer_code,
        "name": customer.name,
        "email": customer.email,
        "company": customer.company,
        "plan": customer.plan,
        "status": customer.status,
        "country": customer.country,
        "phone": customer.phone,
        "notes": customer.notes,
        "last_contact_at": (
            customer.last_contact_at.isoformat() if customer.last_contact_at else None
        ),
    }


class SearchTicketsInput(BaseModel):
    status: str | None = Field(default=None, description="open, in_progress, pending_customer, resolved, closed")
    priority: str | None = Field(default=None, description="low, medium, high, urgent")
    category: str | None = Field(default=None, description="Issue category filter")
    customer_code: str | None = Field(default=None, description="Customer code such as C-001")
    customer_name: str | None = Field(default=None, description="Partial customer name")
    open_only: bool = Field(default=False, description="Only unresolved tickets")
    created_after: datetime | None = None
    created_before: datetime | None = None
    limit: int = Field(default=50, ge=1, le=200)

    @field_validator("status")
    @classmethod
    def _validate_status(cls, value: str | None) -> str | None:
        if value and value not in ("open", "in_progress", "pending_customer", "resolved", "closed"):
            raise ValueError(f"Invalid status: {value}")
        return value

    @field_validator("priority")
    @classmethod
    def _validate_priority(cls, value: str | None) -> str | None:
        if value and value not in ("low", "medium", "high", "urgent"):
            raise ValueError(f"Invalid priority: {value}")
        return value


class GetTicketDetailsInput(BaseModel):
    ticket_code: str | None = Field(default=None, description="Ticket code such as T-1001")
    ticket_id: int | None = Field(default=None, ge=1)


class SearchTicketsTool:
    name = "search_tickets"
    description = "Search support tickets by status, priority, category, date and customer."
    input_model = SearchTicketsInput

    def __init__(self, db: Session) -> None:
        self.repo = TicketRepository(db)

    def run(self, params: SearchTicketsInput) -> dict:
        tickets = self.repo.search(
            status=params.status,
            priority=params.priority,
            category=params.category,
            customer_code=params.customer_code,
            customer_name=params.customer_name,
            open_only=params.open_only,
            created_after=params.created_after,
            created_before=params.created_before,
            limit=params.limit,
        )
        return {
            "count": len(tickets),
            "tickets": [serialize_ticket(t) for t in tickets],
        }


class GetTicketDetailsTool:
    name = "get_ticket_details"
    description = "Retrieve complete information for a ticket, including its customer."
    input_model = GetTicketDetailsInput

    def __init__(self, db: Session) -> None:
        self.repo = TicketRepository(db)

    def run(self, params: GetTicketDetailsInput) -> dict:
        if not params.ticket_code and not params.ticket_id:
            raise ToolExecutionError("Provide ticket_code or ticket_id.")
        ticket = (
            self.repo.get_by_code(params.ticket_code)
            if params.ticket_code
            else self.repo.get_by_id(params.ticket_id)  # type: ignore[arg-type]
        )
        if ticket is None:
            identifier = params.ticket_code or params.ticket_id
            raise NotFoundError(f"Ticket not found: {identifier}")
        return serialize_ticket(ticket, include_customer=True)
