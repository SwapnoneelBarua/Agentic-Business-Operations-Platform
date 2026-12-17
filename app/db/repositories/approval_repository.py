"""Approval persistence operations."""


from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.db.models import ApprovalRequest


class ApprovalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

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
        approval = ApprovalRequest(
            run_id=run_id,
            action_type=action_type,
            title=title,
            description=description,
            payload=payload,
            preview=preview,
            status="pending",
        )
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return approval

    def get(self, approval_id: int) -> ApprovalRequest | None:
        return self.db.get(ApprovalRequest, approval_id)

    def list(
        self, status: str | None = None, run_id: str | None = None, limit: int = 100
    ) -> list[ApprovalRequest]:
        stmt = select(ApprovalRequest)
        if status:
            stmt = stmt.where(ApprovalRequest.status == status)
        if run_id:
            stmt = stmt.where(ApprovalRequest.run_id == run_id)
        stmt = stmt.order_by(ApprovalRequest.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt))

    def decide(
        self, approval: ApprovalRequest, *, approved: bool, note: str = ""
    ) -> ApprovalRequest:
        approval.status = "approved" if approved else "rejected"
        approval.decision_note = note
        approval.decided_at = utcnow()
        self.db.commit()
        self.db.refresh(approval)
        return approval

    def mark_executed(
        self, approval: ApprovalRequest, *, success: bool, result: dict
    ) -> ApprovalRequest:
        approval.status = "executed" if success else "execution_failed"
        approval.execution_result = result
        approval.executed_at = utcnow()
        self.db.commit()
        self.db.refresh(approval)
        return approval
