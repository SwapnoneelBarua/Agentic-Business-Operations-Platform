"""Ticket business operations."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.db.models import Ticket
from app.db.repositories import AuditRepository, TicketRepository
from app.db.repositories.ticket_repository import CLOSED_STATUSES, OPEN_STATUSES


class TicketService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TicketRepository(db)
        self.audit = AuditRepository(db)

    def search(self, **filters) -> list[Ticket]:
        return self.repo.search(**filters)

    def get(self, ticket_id: int) -> Ticket | None:
        return self.repo.get_by_id(ticket_id)

    def get_by_code(self, ticket_code: str) -> Ticket | None:
        return self.repo.get_by_code(ticket_code)

    def stats(self) -> dict:
        by_status = self.repo.counts_by_status()
        by_priority = self.repo.counts_by_priority()
        by_category = self.repo.counts_by_category()
        open_count = sum(by_status.get(s, 0) for s in OPEN_STATUSES)
        resolved_count = sum(by_status.get(s, 0) for s in CLOSED_STATUSES)
        high_open = len(
            self.repo.search(priorities=["high", "urgent"], statuses=list(OPEN_STATUSES), limit=500)
        )
        return {
            "total": self.repo.count(),
            "open": open_count,
            "high_priority_open": high_open,
            "resolved": resolved_count,
            "by_status": by_status,
            "by_priority": by_priority,
            "by_category": by_category,
        }

    def update(
        self,
        ticket: Ticket,
        *,
        status: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
        resolution_summary: str | None = None,
        actor: str = "system",
        run_id: str = "",
    ) -> Ticket:
        changes: dict[str, object] = {}
        if status is not None and status != ticket.status:
            changes["status"] = status
            ticket.status = status
            if status in CLOSED_STATUSES:
                ticket.resolved_at = ticket.resolved_at or utcnow()
            else:
                ticket.resolved_at = None
        if priority is not None and priority != ticket.priority:
            changes["priority"] = priority
            ticket.priority = priority
        if assignee is not None and assignee != ticket.assignee:
            changes["assignee"] = assignee
            ticket.assignee = assignee
        if resolution_summary is not None and resolution_summary != ticket.resolution_summary:
            changes["resolution_summary"] = resolution_summary
            ticket.resolution_summary = resolution_summary
        ticket.updated_at = utcnow()
        self.db.commit()
        self.db.refresh(ticket)
        if changes:
            self.audit.record(
                "ticket_updated",
                run_id=run_id,
                actor=actor,
                entity_type="ticket",
                entity_id=ticket.ticket_code,
                message=f"Updated ticket {ticket.ticket_code}",
                details=changes,
            )
        return ticket
