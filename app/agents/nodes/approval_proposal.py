"""Email approval proposal node."""

from __future__ import annotations

from app.agents.state import AgentState, add_step


def propose_approval_node(state: AgentState, *, registry) -> AgentState:
    drafts = state.get("email_drafts") or []
    if not drafts:
        steps = add_step(
            state,
            "approval_proposal",
            "skipped",
            "No email drafts to propose for approval.",
        )
        return {**state, "approval_required": False, "steps": steps}

    from app.services.approval_service import ApprovalService

    db = registry.get("search_tickets").runner.repo.db
    approvals = ApprovalService(db)
    emails = [
        {
            "to": d["to"],
            "subject": d["subject"],
            "body": d["body"],
            "ticket_code": d["ticket_code"],
            "customer_code": d["customer_code"],
            "recipient_name": d["recipient_name"],
        }
        for d in drafts
    ]
    preview_lines = [f"Send {len(emails)} customer email(s) (simulated delivery):", ""]
    for e in emails:
        preview_lines.append(f"- To: {e['recipient_name']} <{e['to']}> | {e['ticket_code']}")
        preview_lines.append(f"  Subject: {e['subject']}")
    approval = approvals.create(
        run_id=state.get("run_id", ""),
        action_type="send_customer_emails",
        title=f"Send {len(emails)} customer follow-up email(s)",
        description=(
            "Approve to simulate sending the drafted customer follow-up emails. "
            "No real email is sent in the MVP."
        ),
        payload={"emails": emails},
        preview="\n".join(preview_lines),
    )
    steps = add_step(
        state,
        "approval_proposal",
        "completed",
        f"Approval request {approval.id} created.",
    )
    return {
        **state,
        "approval_id": approval.id,
        "approval_required": True,
        "proposed_action": {"action_type": approval.action_type, "approval_id": approval.id},
        "steps": steps,
    }
