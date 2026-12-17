"""Human approval service and approved-action execution."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import ApprovalError, NotFoundError, OpsPilotError
from app.db.base import utcnow
from app.db.models import ApprovalRequest, Ticket
from app.db.repositories import ApprovalRepository, AuditRepository, TicketRepository
from app.db.repositories.ticket_repository import CLOSED_STATUSES
from app.integrations.email import EmailMessage, get_email_provider

SUPPORTED_ACTIONS = ("send_customer_emails", "update_ticket_status", "assign_ticket")


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ApprovalRepository(db)
        self.audit = AuditRepository(db)
        self.tickets = TicketRepository(db)

    def create(
        self,
        *,
        run_id: str,
        action_type: str,
        title: str,
        description: str,
        payload: dict,
        preview: str,
    ) -> ApprovalRequest:
        if action_type not in SUPPORTED_ACTIONS:
            raise ApprovalError(f"Unsupported approval action: {action_type}")
        approval = self.repo.create(
            run_id=run_id,
            action_type=action_type,
            title=title,
            description=description,
            payload=payload,
            preview=preview,
        )
        self.audit.record(
            "approval_requested",
            run_id=run_id,
            actor="agent",
            entity_type="approval",
            entity_id=str(approval.id),
            message=title,
            details={"action_type": action_type},
        )
        return approval

    def list(self, status: str | None = None, run_id: str | None = None) -> list[ApprovalRequest]:
        return self.repo.list(status=status, run_id=run_id)

    def get(self, approval_id: int) -> ApprovalRequest:
        approval = self.repo.get(approval_id)
        if approval is None:
            raise NotFoundError(f"Approval request not found: {approval_id}")
        return approval

    def approve(self, approval_id: int, *, note: str = "", actor: str = "operator") -> ApprovalRequest:
        approval = self.get(approval_id)
        if approval.status != "pending":
            raise ApprovalError(
                f"Approval {approval_id} is '{approval.status}' and cannot be approved."
            )
        approval = self.repo.decide(approval, approved=True, note=note)
        self.audit.record(
            "approval_granted",
            run_id=approval.run_id,
            actor=actor,
            entity_type="approval",
            entity_id=str(approval.id),
            message=f"Approved: {approval.title}",
            details={"note": note},
        )
        return self.execute(approval, actor=actor)

    def reject(self, approval_id: int, *, note: str = "", actor: str = "operator") -> ApprovalRequest:
        approval = self.get(approval_id)
        if approval.status != "pending":
            raise ApprovalError(
                f"Approval {approval_id} is '{approval.status}' and cannot be rejected."
            )
        approval = self.repo.decide(approval, approved=False, note=note)
        self.audit.record(
            "approval_rejected",
            run_id=approval.run_id,
            actor=actor,
            entity_type="approval",
            entity_id=str(approval.id),
            message=f"Rejected: {approval.title}",
            details={"note": note},
        )
        return approval

    def execute(self, approval: ApprovalRequest, *, actor: str = "operator") -> ApprovalRequest:
        """Execute an approved action. Rejected or pending actions can never execute."""
        if approval.status != "approved":
            raise ApprovalError(
                f"Approval {approval.id} has status '{approval.status}'. "
                "Only approved actions can execute."
            )
        handlers = {
            "send_customer_emails": self._execute_send_emails,
            "update_ticket_status": self._execute_update_ticket_status,
            "assign_ticket": self._execute_assign_ticket,
        }
        try:
            result = handlers[approval.action_type](approval.payload or {})
            success = True
        except OpsPilotError as exc:
            result = {"error": exc.message}
            success = False
        except Exception as exc:  # noqa: BLE001 - record unexpected execution failures
            result = {"error": str(exc)}
            success = False
        approval = self.repo.mark_executed(approval, success=success, result=result)
        self.audit.record(
            "action_executed" if success else "action_execution_failed",
            run_id=approval.run_id,
            actor=actor,
            entity_type="approval",
            entity_id=str(approval.id),
            message=f"Executed: {approval.title}",
            details=result,
        )
        return approval

    def _execute_send_emails(self, payload: dict) -> dict:
        provider = get_email_provider()
        emails = payload.get("emails") or []
        if not emails:
            raise ApprovalError("No emails in approval payload.")
        results = []
        for item in emails:
            message = EmailMessage(
                to=item["to"],
                subject=item["subject"],
                body=item["body"],
                ticket_code=item.get("ticket_code", ""),
                customer_code=item.get("customer_code", ""),
            )
            send_result = provider.send(message)
            results.append(
                {
                    "to": message.to,
                    "subject": message.subject,
                    "ticket_code": message.ticket_code,
                    "message_id": send_result.message_id,
                    "provider": send_result.provider,
                    "success": send_result.success,
                    "detail": send_result.detail,
                }
            )
        return {"provider": "simulated", "emails_sent": len(results), "results": results}

    def _execute_update_ticket_status(self, payload: dict) -> dict:
        ticket = self._load_ticket(payload)
        new_status = payload.get("status")
        if new_status not in ("open", "in_progress", "pending_customer", "resolved", "closed"):
            raise ApprovalError(f"Invalid ticket status: {new_status}")
        ticket.status = new_status
        ticket.updated_at = utcnow()
        if new_status in CLOSED_STATUSES:
            ticket.resolved_at = ticket.resolved_at or utcnow()
        else:
            ticket.resolved_at = None
        self.db.commit()
        return {"ticket_code": ticket.ticket_code, "status": ticket.status}

    def _execute_assign_ticket(self, payload: dict) -> dict:
        ticket = self._load_ticket(payload)
        assignee = (payload.get("assignee") or "").strip()
        if not assignee:
            raise ApprovalError("Assignee is required.")
        ticket.assignee = assignee
        ticket.updated_at = utcnow()
        self.db.commit()
        return {"ticket_code": ticket.ticket_code, "assignee": ticket.assignee}

    def _load_ticket(self, payload: dict) -> Ticket:
        code = payload.get("ticket_code")
        ticket = self.tickets.get_by_code(code) if code else None
        if ticket is None:
            raise NotFoundError(f"Ticket not found: {code}")
        return ticket
