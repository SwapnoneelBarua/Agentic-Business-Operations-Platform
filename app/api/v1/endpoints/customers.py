"""Customer API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.db.repositories import CustomerRepository
from app.db.session import get_db
from app.schemas.customer import CustomerOut
from app.schemas.ticket import TicketOut
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/customers", dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[CustomerOut])
def list_customers(
    q: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return CustomerRepository(db).search(query=q, limit=limit)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = CustomerRepository(db).get_by_id(customer_id)
    if customer is None:
        raise NotFoundError(f"Customer not found: {customer_id}")
    return customer


@router.get("/{customer_id}/tickets", response_model=list[TicketOut])
def customer_tickets(customer_id: int, db: Session = Depends(get_db)):
    if CustomerRepository(db).get_by_id(customer_id) is None:
        raise NotFoundError(f"Customer not found: {customer_id}")
    return TicketService(db).search(customer_id=customer_id, limit=500)
