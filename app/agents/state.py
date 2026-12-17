"""Shared agent state definitions."""

from __future__ import annotations

from typing import Any, TypedDict


class PlanStep(TypedDict, total=False):
    step: str
    tool: str | None
    arguments: dict[str, Any]
    description: str


class AgentState(TypedDict, total=False):
    run_id: str
    user_request: str
    intent: str
    intent_confidence: str
    plan: list[PlanStep]
    tool_calls: list[dict[str, Any]]
    tool_results: dict[str, Any]
    tickets: list[dict[str, Any]]
    analysis: dict[str, Any]
    report: str
    email_drafts: list[dict[str, Any]]
    proposed_action: dict[str, Any] | None
    approval_required: bool
    approval_id: int | None
    verification: dict[str, Any]
    errors: list[str]
    steps: list[dict[str, Any]]
    llm_used: bool
    final_status: str
    final_response: str


def add_step(state: AgentState, name: str, status: str, detail: str = "") -> list[dict]:
    steps = list(state.get("steps") or [])
    steps.append({"step": name, "status": status, "detail": detail})
    return steps
