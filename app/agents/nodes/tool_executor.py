"""Tool execution node."""

from __future__ import annotations

from app.agents.state import AgentState
from app.core.config import settings
from app.core.exceptions import OpsPilotError
from app.core.logging import get_logger, log_event
from app.tools.registry import ToolRegistry

logger = get_logger(__name__)

PROPOSAL_TOOLS = {"propose_ticket_status_update", "propose_ticket_assignment"}


def _execute_proposal(
    tool: str, arguments: dict, state: AgentState, registry: ToolRegistry
) -> dict:
    from app.services.approval_service import ApprovalService

    db = registry.get("search_tickets").runner.repo.db
    approvals = ApprovalService(db)
    ticket_code = arguments.get("ticket_code", "")
    if not ticket_code:
        raise OpsPilotError("A ticket code (for example T-1001) is required for this action.")
    ticket = registry.execute("get_ticket_details", {"ticket_code": ticket_code})
    if tool == "propose_ticket_status_update":
        new_status = arguments.get("status", "resolved")
        approval = approvals.create(
            run_id=state.get("run_id", ""),
            action_type="update_ticket_status",
            title=f"Update ticket {ticket_code} status to {new_status}",
            description=(
                f"Proposed status change for ticket {ticket_code} "
                f"({ticket['subject']}): {ticket['status']} -> {new_status}."
            ),
            payload={"ticket_code": ticket_code, "status": new_status},
            preview=(
                f"Ticket: {ticket_code}\n"
                f"Subject: {ticket['subject']}\n"
                f"Customer: {ticket['customer']['name']} ({ticket['customer']['customer_code']})\n"
                f"Current status: {ticket['status']}\n"
                f"Proposed status: {new_status}"
            ),
        )
    else:
        assignee = arguments.get("assignee", "Support Team")
        approval = approvals.create(
            run_id=state.get("run_id", ""),
            action_type="assign_ticket",
            title=f"Assign ticket {ticket_code} to {assignee}",
            description=(
                f"Proposed assignment for ticket {ticket_code} ({ticket['subject']}): "
                f"{ticket['assignee'] or 'unassigned'} -> {assignee}."
            ),
            payload={"ticket_code": ticket_code, "assignee": assignee},
            preview=(
                f"Ticket: {ticket_code}\n"
                f"Subject: {ticket['subject']}\n"
                f"Current assignee: {ticket['assignee'] or 'unassigned'}\n"
                f"Proposed assignee: {assignee}"
            ),
        )
    return {"approval_id": approval.id, "action_type": approval.action_type}


def execute_tools_node(state: AgentState, *, registry: ToolRegistry) -> AgentState:
    plan = state.get("plan") or []
    tool_calls = list(state.get("tool_calls") or [])
    tool_results = dict(state.get("tool_results") or {})
    tickets = list(state.get("tickets") or [])
    analysis = dict(state.get("analysis") or {})
    email_drafts = list(state.get("email_drafts") or [])
    approval_id = state.get("approval_id")
    errors = list(state.get("errors") or [])
    steps = list(state.get("steps") or [])

    for step in plan:
        tool_name = step.get("tool")
        arguments = dict(step.get("arguments") or {})
        if tool_name == "draft_email" and arguments.pop("_fanout_ticket_codes", False):
            # Fan out to affected tickets, one per customer, capped.
            seen_customers: set[str] = set()
            candidates = []
            for ticket in tickets:
                if ticket["customer_id"] in seen_customers:
                    continue
                if ticket["status"] in ("resolved", "closed"):
                    continue
                seen_customers.add(ticket["customer_id"])
                candidates.append(ticket)
            candidates = candidates[: settings.max_email_drafts]
            for ticket in candidates:
                call_args = {"ticket_code": ticket["ticket_code"], "tone": arguments.get("tone", "professional")}
                tool_calls.append({"tool": tool_name, "arguments": call_args})
                try:
                    result = registry.execute(tool_name, call_args)
                    tool_results.setdefault(tool_name, [])
                    tool_results[tool_name].append(result)
                    email_drafts.append(result)
                except OpsPilotError as exc:
                    errors.append(exc.message)
            steps.append(
                {
                    "step": "tool_execution",
                    "status": "completed" if email_drafts else "failed",
                    "detail": f"draft_email drafted {len(email_drafts)} email(s).",
                }
            )
            log_event(logger, "tool_fanout_completed", tool=tool_name, count=len(email_drafts))
            continue

        tool_calls.append({"tool": tool_name, "arguments": arguments})
        try:
            if tool_name in PROPOSAL_TOOLS:
                result = _execute_proposal(tool_name, arguments, state, registry)
            else:
                result = registry.execute(tool_name, arguments)
        except OpsPilotError as exc:
            errors.append(f"{tool_name}: {exc.message}")
            tool_results.setdefault(tool_name, {"error": exc.message})
            steps.append({"step": "tool_execution", "status": "failed", "detail": f"{tool_name}: {exc.message}"})
            continue

        if tool_name == "search_tickets":
            tickets = result["tickets"]
            tool_results[tool_name] = {"count": result["count"]}
        elif tool_name == "analyze_ticket_trends":
            analysis = result
            tool_results[tool_name] = result
        elif tool_name == "generate_report":
            tool_results[tool_name] = result
        elif tool_name == "get_ticket_details":
            tool_results[tool_name] = result
        elif tool_name in PROPOSAL_TOOLS:
            # Proposal metadata is recorded above; keep raw result out of tool_results
            pass
        else:
            tool_results[tool_name] = result

        if tool_name == "propose_ticket_status_update" and result.get("approval_id"):
            approval_id = result["approval_id"]
        if tool_name == "propose_ticket_assignment" and result.get("approval_id"):
            approval_id = result["approval_id"]

        steps.append({"step": "tool_execution", "status": "completed", "detail": f"{tool_name} completed."})
        log_event(logger, "tool_executed", tool=tool_name, status="ok")

    return {
        **state,
        "tool_calls": tool_calls,
        "tool_results": tool_results,
        "tickets": tickets,
        "analysis": analysis,
        "email_drafts": email_drafts,
        "approval_id": approval_id,
        "errors": errors,
        "steps": steps,
    }
