"""Ticket API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.customer import CustomerOut

Priority = Literal["low", "medium", "high", "urgent"]
Status = Literal["open", "in_progress", "pending_customer", "resolved", "closed"]
Category = Literal[
    "billing",
    "authentication",
    "performance",
    "data_export",
    "integrations",
    "onboarding",
    "bug",
    "feature_request",
    "security",
]


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_code: str
    customer_id: int
    subject: str
    description: str
    priority: str
    status: str
    category: str
    assignee: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    resolution_summary: str


class TicketDetailOut(TicketOut):
    customer: CustomerOut


class TicketSearchQuery(BaseModel):
    status: Status | None = None
    priority: Priority | None = None
    category: Category | None = None
    customer_id: int | None = Field(default=None, ge=1)
    customer_code: str | None = None
    search: str | None = None
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class TicketUpdate(BaseModel):
    status: Status | None = None
    priority: Priority | None = None
    assignee: str | None = Field(default=None, max_length=120)
    resolution_summary: str | None = None


class TicketStats(BaseModel):
    total: int
    open: int
    high_priority_open: int
    resolved: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
    by_category: dict[str, int]
