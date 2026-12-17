"""Approval API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.db.session import get_db
from app.schemas.approval import ApprovalDecision, ApprovalOut
from app.services.approval_service import ApprovalService

router = APIRouter(prefix="/approvals", dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[ApprovalOut])
def list_approvals(
    status: str | None = Query(default=None),
    run_id: str | None = None,
    db: Session = Depends(get_db),
):
    return ApprovalService(db).list(status=status, run_id=run_id)


@router.get("/{approval_id}", response_model=ApprovalOut)
def get_approval(approval_id: int, db: Session = Depends(get_db)):
    return ApprovalService(db).get(approval_id)


@router.post("/{approval_id}/approve", response_model=ApprovalOut)
def approve(approval_id: int, payload: ApprovalDecision | None = None, db: Session = Depends(get_db)):
    note = payload.note if payload else ""
    return ApprovalService(db).approve(approval_id, note=note)


@router.post("/{approval_id}/reject", response_model=ApprovalOut)
def reject(approval_id: int, payload: ApprovalDecision | None = None, db: Session = Depends(get_db)):
    note = payload.note if payload else ""
    return ApprovalService(db).reject(approval_id, note=note)
