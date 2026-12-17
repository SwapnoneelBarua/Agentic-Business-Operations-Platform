"""Report / response generation node."""

from __future__ import annotations

from app.agents.state import AgentState, add_step


def _deterministic_summary(state: AgentState) -> str:
    intent = state.get("intent", "")
    analysis = state.get("analysis") or {}
    tickets = state.get("tickets") or []
    tool_results = state.get("tool_results") or {}
    drafts = state.get("email_drafts") or []

    if intent == "ticket_search":
        lines = [f"Found {len(tickets)} matching ticket(s)."]
        for t in tickets[:10]:
            lines.append(
                f"- {t['ticket_code']} [{t['priority']}/{t['status']}] {t['subject']}"
            )
        if len(tickets) > 10:
            lines.append(f"... and {len(tickets) - 10} more.")
        return "\n".join(lines)

    if intent == "ticket_analysis":
        return _analysis_text(analysis)

    if intent in ("management_report", "report_and_analysis"):
        content = (tool_results.get("generate_report") or {}).get("content", "")
        if content:
            return content
        return _analysis_text(analysis)

    if intent in ("customer_followup", "analysis_and_followup"):
        parts = []
        if analysis:
            parts.append(_analysis_text(analysis))
        parts.append(f"Prepared {len(drafts)} customer follow-up email draft(s) for approval.")
        for d in drafts[:5]:
            parts.append(f"- {d['ticket_code']} -> {d['recipient_name']} <{d['to']}>: {d['subject']}")
        return "\n".join(parts)

    if intent in ("ticket_status_update", "ticket_assignment"):
        return (
            "A consequential action was proposed and requires human approval. "
            f"Approval request id: {state.get('approval_id')}."
        )

    return "Request could not be processed."


def _analysis_text(analysis: dict) -> str:
    if not analysis:
        return "No analysis available."
    lines = [
        f"Tickets analysed: {analysis.get('total_tickets', 0)}",
        f"By status: {analysis.get('by_status', {})}",
        f"By priority: {analysis.get('by_priority', {})}",
        f"By category: {analysis.get('by_category', {})}",
        "Recurring issues:",
    ]
    for issue in analysis.get("recurring_issues", [])[:5]:
        lines.append(
            f"- {issue['category']}: {issue['ticket_count']} tickets "
            f"(keywords: {', '.join(issue.get('keywords', []))})"
        )
    return "\n".join(lines)


def generate_response_node(state: AgentState, *, llm=None) -> AgentState:
    summary = _deterministic_summary(state)
    llm_used = state.get("llm_used", False)
    if llm is not None and state.get("verification", {}).get("valid"):
        try:
            from pathlib import Path

            prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "analyst.md"
            system = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
            prompt = (
                "Write a concise management summary using ONLY the verified data below. "
                "Do not invent customer details or ticket facts.\n\n"
                f"User request: {state['user_request']}\n\n"
                f"Verified data:\n{summary}"
            )
            response = llm.complete(system, prompt, max_tokens=600)
            if response.content.strip():
                summary = response.content.strip()
                llm_used = True
        except Exception:  # noqa: BLE001 - deterministic summary remains the fallback
            pass
    steps = add_step(state, "response_generation", "completed", "Response generated.")
    return {**state, "final_response": summary, "llm_used": llm_used, "steps": steps}
