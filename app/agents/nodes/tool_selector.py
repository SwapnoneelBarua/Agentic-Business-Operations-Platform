"""Tool selection node."""

from __future__ import annotations

from app.agents.state import AgentState, add_step
from app.tools.registry import ToolRegistry

PROPOSAL_TOOLS = {"propose_ticket_status_update", "propose_ticket_assignment"}


def tool_selection_node(state: AgentState, *, registry: ToolRegistry) -> AgentState:
    plan = state.get("plan") or []
    known = set(registry.names()) | PROPOSAL_TOOLS
    invalid = [step.get("tool") for step in plan if step.get("tool") not in known]
    if invalid:
        message = f"Plan references unregistered tools: {', '.join(map(str, invalid))}"
        return {
            **state,
            "plan": [],
            "errors": [*state.get("errors", []), message],
            "steps": add_step(state, "tool_selection", "failed", message),
        }
    steps = add_step(
        state,
        "tool_selection",
        "completed",
        f"Selected {len(plan)} tool step(s).",
    )
    return {**state, "steps": steps}
