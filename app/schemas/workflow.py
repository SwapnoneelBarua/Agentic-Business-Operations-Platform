"""Workflow API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkflowRequest(BaseModel):
    request: str = Field(min_length=3, max_length=4000)


class WorkflowRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: str
    user_request: str
    status: str
    intent: str
    plan: list
    steps: list
    tool_calls: list
    tool_results: dict
    report: str
    email_drafts: list
    approval_id: int | None
    error: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class WorkflowRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: str
    user_request: str
    status: str
    intent: str
    approval_id: int | None
    created_at: datetime
    completed_at: datetime | None
