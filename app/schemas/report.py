"""Report API schemas."""

from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    status: str | None = None
    priority: str | None = None
    category: str | None = None
    open_only: bool = False
    format: str = Field(default="markdown", pattern="^(markdown|csv)$")


class ReportOut(BaseModel):
    format: str
    content: str
    filename: str
    ticket_count: int
