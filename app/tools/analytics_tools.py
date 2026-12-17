"""Analytics tools exposed to agents."""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.db.repositories import TicketRepository


class AnalyzeTrendsInput(BaseModel):
    status: str | None = None
    priority: str | None = None
    category: str | None = None
    customer_code: str | None = None
    open_only: bool = False
    created_after: datetime | None = None
    created_before: datetime | None = None
    min_recurring_count: int = Field(default=2, ge=1, le=100)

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


class AnalyzeTicketTrendsTool:
    name = "analyze_ticket_trends"
    description = (
        "Calculate ticket counts, frequent issue categories, priority distribution "
        "and recurring problems."
    )
    input_model = AnalyzeTrendsInput

    def __init__(self, db: Session) -> None:
        self.repo = TicketRepository(db)

    def run(self, params: AnalyzeTrendsInput) -> dict:
        tickets = self.repo.search(
            status=params.status,
            priority=params.priority,
            category=params.category,
            customer_code=params.customer_code,
            open_only=params.open_only,
            created_after=params.created_after,
            created_before=params.created_before,
            limit=500,
        )
        status_counts = Counter(t.status for t in tickets)
        priority_counts = Counter(t.priority for t in tickets)
        category_counts = Counter(t.category for t in tickets)
        customer_counts = Counter(t.customer.customer_code for t in tickets if t.customer)

        # Monthly creation trend for the last 6 months represented in data.
        monthly = Counter(t.created_at.strftime("%Y-%m") for t in tickets)
        monthly_trend = [{"month": m, "count": c} for m, c in sorted(monthly.items())[-6:]]

        recurring = self.repo.recurring_issues(tickets, min_count=params.min_recurring_count)
        return {
            "total_tickets": len(tickets),
            "by_status": dict(status_counts),
            "by_priority": dict(priority_counts),
            "by_category": dict(category_counts),
            "top_customers": [
                {"customer_code": code, "ticket_count": count}
                for code, count in customer_counts.most_common(10)
            ],
            "monthly_trend": monthly_trend,
            "recurring_issues": recurring,
        }
