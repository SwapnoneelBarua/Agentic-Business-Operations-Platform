"""Ticket API endpoints."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.db.repositories.ticket_repository import OPEN_STATUSES
from app.db.session import get_db
from app.schemas.ticket import TicketDetailOut, TicketOut, TicketStats, TicketUpdate
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[TicketOut])
def search_tickets(
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    customer_code: str | None = None,
    customer_name: str | None = None,
    open_only: bool = False,
    search: str | None = None,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list:
    service = TicketService(db)
    return service.search(
        status=status,
        priority=priority,
        category=category,
        customer_code=customer_code,
        customer_name=customer_name,
        open_only=open_only,
        search_text=search,
        created_after=created_after,
        created_before=created_before,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=TicketStats)
def ticket_stats(db: Session = Depends(get_db)) -> dict:
    return TicketService(db).stats()


@router.get("/open", response_model=list[TicketOut])
def open_tickets(
    limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)
) -> list:
    return TicketService(db).search(statuses=list(OPEN_STATUSES), limit=limit)


@router.get("/{ticket_id}", response_model=TicketDetailOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = TicketService(db).get(ticket_id)
    if ticket is None:
        raise NotFoundError(f"Ticket not found: {ticket_id}")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, payload: TicketUpdate, db: Session = Depends(get_db)):
    service = TicketService(db)
    ticket = service.get(ticket_id)
    if ticket is None:
        raise NotFoundError(f"Ticket not found: {ticket_id}")
    return service.update(
        ticket,
        status=payload.status,
        priority=payload.priority,
        assignee=payload.assignee,
        resolution_summary=payload.resolution_summary,
        actor="operator",
    )
