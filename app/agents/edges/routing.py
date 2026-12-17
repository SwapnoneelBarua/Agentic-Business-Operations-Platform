"""Conditional agent workflow routing."""

from __future__ import annotations

from app.agents.state import AgentState


def after_plan(state: AgentState) -> str:
    if state.get("intent") == "unsupported" or not state.get("plan"):
        return "end"
    return "tools"


def after_tools(state: AgentState) -> str:
    if state.get("approval_id") or state.get("email_drafts"):
        return "approval"
    return "verify"


def after_verify(state: AgentState) -> str:
    if state.get("verification", {}).get("valid"):
        return "respond"
    return "respond"


def after_response(state: AgentState) -> str:
    return "end"
