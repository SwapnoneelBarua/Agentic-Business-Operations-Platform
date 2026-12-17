"""Workflow database model."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin

WORKFLOW_STATUSES = (
    "running",
    "awaiting_approval",
    "completed",
    "rejected",
    "failed",
)


class WorkflowRun(TimestampMixin, Base):
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    user_request: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), index=True, default="running", nullable=False)
    intent: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    plan: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    steps: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tool_calls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tool_results: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    report: Mapped[str] = mapped_column(Text, default="", nullable=False)
    email_drafts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    approval_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str] = mapped_column(Text, default="", nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
