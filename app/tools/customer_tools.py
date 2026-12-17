"""Customer tools exposed to agents."""

from __future__ import annotations

from pydantic import BaseModel, model_validator
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ToolExecutionError
from app.db.repositories import CustomerRepository, TicketRepository
from app.tools.ticket_tools import serialize_customer


class GetCustomerInput(BaseModel):
    customer_code: str | None = None
    customer_id: int | None = None
    ticket_code: str | None = None

    @model_validator(mode="after")
    def _require_identifier(self) -> GetCustomerInput:
        if not self.customer_code and self.customer_id is None and not self.ticket_code:
            raise ValueError("Provide customer_code, customer_id or ticket_code.")
        return self


class GetCustomerTool:
    name = "get_customer"
    description = "Retrieve customer details by customer code, customer id, or ticket code."
    input_model = GetCustomerInput

    def __init__(self, db: Session) -> None:
        self.customers = CustomerRepository(db)
        self.tickets = TicketRepository(db)

    def run(self, params: GetCustomerInput) -> dict:
        customer = None
        if params.customer_code:
            customer = self.customers.get_by_code(params.customer_code)
        elif params.customer_id is not None:
            customer = self.customers.get_by_id(params.customer_id)
        elif params.ticket_code:
            ticket = self.tickets.get_by_code(params.ticket_code)
            if ticket is None:
                raise NotFoundError(f"Ticket not found: {params.ticket_code}")
            customer = ticket.customer
        if customer is None:
            raise ToolExecutionError("Customer not found.")
        return serialize_customer(customer)
