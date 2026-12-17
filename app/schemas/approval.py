"""Approval API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: str
    action_type: str
    title: str
    description: str
    payload: dict
    preview: str
    status: str
    decision_note: str
    decided_at: datetime | None
    executed_at: datetime | None
    execution_result: dict
    created_at: datetime
    updated_at: datetime


class ApprovalDecision(BaseModel):
    note: str = Field(default="", max_length=1000)
