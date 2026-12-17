"""Agent output verification node."""

from __future__ import annotations

from app.agents.state import AgentState, add_step


def verify_results_node(state: AgentState) -> AgentState:
    errors = list(state.get("errors") or [])
    verification: dict = {"valid": True, "issues": []}
    tool_results = state.get("tool_results") or {}
    intent = state.get("intent", "unsupported")
    tickets = state.get("tickets") or []
    analysis = state.get("analysis") or {}

    if intent == "unsupported":
        verification["valid"] = False
        verification["issues"].append("Unsupported request.")
    else:
        for name, result in tool_results.items():
            if isinstance(result, dict) and "error" in result:
                verification["issues"].append(f"Tool '{name}' failed: {result['error']}")

        if intent in ("ticket_analysis", "analysis_and_followup", "report_and_analysis"):
            if not analysis or "total_tickets" not in analysis:
                verification["issues"].append("Analysis result is missing.")

        if intent in ("management_report", "report_and_analysis"):
            report = (tool_results.get("generate_report") or {}).get("content", "")
            if not report:
                verification["issues"].append("Report content is empty.")

        if intent in ("customer_followup", "analysis_and_followup"):
            drafts = state.get("email_drafts") or []
            if not drafts:
                verification["issues"].append("No email drafts were generated.")
            # Ground every draft in a real ticket result; never invent customer details.
            known_tickets = {t["ticket_code"]: t for t in tickets}
            for draft in drafts:
                code = draft.get("ticket_code")
                if code not in known_tickets:
                    verification["issues"].append(
                        f"Draft references unknown ticket {code}."
                    )

    if verification["issues"]:
        verification["valid"] = False
    steps = add_step(
        state,
        "result_verification",
        "completed" if verification["valid"] else "failed",
        "; ".join(verification["issues"]) if verification["issues"] else "All results verified.",
    )
    return {
        **state,
        "verification": verification,
        "errors": errors + verification["issues"],
        "steps": steps,
    }
