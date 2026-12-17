"""Ticket persistence operations."""

from collections import Counter, defaultdict
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Customer, Ticket

OPEN_STATUSES = ("open", "in_progress", "pending_customer")
CLOSED_STATUSES = ("resolved", "closed")


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def search(
        self,
        *,
        status: str | None = None,
        statuses: list[str] | None = None,
        open_only: bool = False,
        priority: str | None = None,
        priorities: list[str] | None = None,
        category: str | None = None,
        customer_id: int | None = None,
        customer_code: str | None = None,
        customer_name: str | None = None,
        created_after: datetime | None = None,
        created_before: datetime | None = None,
        search_text: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Ticket]:
        stmt = select(Ticket).options(joinedload(Ticket.customer)).join(Customer)
        if status:
            stmt = stmt.where(Ticket.status == status)
        if statuses:
            stmt = stmt.where(Ticket.status.in_(statuses))
        if open_only:
            stmt = stmt.where(Ticket.status.in_(OPEN_STATUSES))
        if priority:
            stmt = stmt.where(Ticket.priority == priority)
        if priorities:
            stmt = stmt.where(Ticket.priority.in_(priorities))
        if category:
            stmt = stmt.where(Ticket.category == category)
        if customer_id is not None:
            stmt = stmt.where(Ticket.customer_id == customer_id)
        if customer_code:
            stmt = stmt.where(Customer.customer_code == customer_code)
        if customer_name:
            stmt = stmt.where(Customer.name.ilike(f"%{customer_name}%"))
        if created_after:
            stmt = stmt.where(Ticket.created_at >= created_after)
        if created_before:
            stmt = stmt.where(Ticket.created_at <= created_before)
        if search_text:
            like = f"%{search_text}%"
            stmt = stmt.where(Ticket.subject.ilike(like) | Ticket.description.ilike(like))
        stmt = stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt).unique())

    def get_by_id(self, ticket_id: int) -> Ticket | None:
        stmt = (
            select(Ticket)
            .options(joinedload(Ticket.customer))
            .where(Ticket.id == ticket_id)
        )
        return self.db.scalars(stmt).unique().first()

    def get_by_code(self, ticket_code: str) -> Ticket | None:
        stmt = (
            select(Ticket)
            .options(joinedload(Ticket.customer))
            .where(Ticket.ticket_code == ticket_code)
        )
        return self.db.scalars(stmt).unique().first()

    def count(self) -> int:
        return self.db.scalar(select(func.count(Ticket.id))) or 0

    def counts_by_status(self) -> dict[str, int]:
        rows = self.db.execute(
            select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        ).all()
        return {status: count for status, count in rows}

    def counts_by_priority(self) -> dict[str, int]:
        rows = self.db.execute(
            select(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority)
        ).all()
        return {priority: count for priority, count in rows}

    def counts_by_category(self) -> dict[str, int]:
        rows = self.db.execute(
            select(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category)
        ).all()
        return {category: count for category, count in rows}

    def recurring_issues(
        self, tickets: list[Ticket], min_count: int = 2
    ) -> list[dict]:
        """Group tickets by category and subject keywords to find recurring problems."""
        by_category: dict[str, list[Ticket]] = defaultdict(list)
        for ticket in tickets:
            by_category[ticket.category].append(ticket)

        results: list[dict] = []
        for category, items in sorted(by_category.items(), key=lambda kv: -len(kv[1])):
            if len(items) < min_count:
                continue
            subject_words: Counter[str] = Counter()
            for item in items:
                for word in item.subject.lower().replace("-", " ").split():
                    cleaned = word.strip(".,:;!?()[]'\"")
                    if len(cleaned) > 3 and cleaned not in _STOPWORDS:
                        subject_words[cleaned] += 1
            top_keywords = [word for word, _ in subject_words.most_common(5)]
            results.append(
                {
                    "category": category,
                    "ticket_count": len(items),
                    "ticket_codes": [t.ticket_code for t in items[:20]],
                    "priorities": dict(Counter(t.priority for t in items)),
                    "keywords": top_keywords,
                    "sample_subjects": [t.subject for t in items[:3]],
                }
            )
        return results


_STOPWORDS = {
    "with",
    "from",
    "that",
    "this",
    "have",
    "when",
    "cannot",
    "unable",
    "issue",
    "error",
    "fails",
    "failed",
    "after",
    "into",
    "your",
    "account",
    "please",
    "does",
    "not",
}
