"""Workflow persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.db.models import AuditRecord, WorkflowRun


class WorkflowRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, run_id: str, user_request: str) -> WorkflowRun:
        run = WorkflowRun(run_id=run_id, user_request=user_request, status="running")
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def get(self, run_id: str) -> WorkflowRun | None:
        return self.db.scalar(select(WorkflowRun).where(WorkflowRun.run_id == run_id))

    def list(self, limit: int = 20) -> list[WorkflowRun]:
        stmt = select(WorkflowRun).order_by(WorkflowRun.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt))

    def update(self, run: WorkflowRun, **fields) -> WorkflowRun:
        for key, value in fields.items():
            setattr(run, key, value)
        self.db.commit()
        self.db.refresh(run)
        return run

    def mark_completed(self, run: WorkflowRun, status: str, error: str = "") -> WorkflowRun:
        run.status = status
        run.error = error
        run.completed_at = utcnow()
        self.db.commit()
        self.db.refresh(run)
        return run


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record(
        self,
        event_type: str,
        *,
        run_id: str = "",
        actor: str = "system",
        entity_type: str = "",
        entity_id: str = "",
        message: str = "",
        details: dict | None = None,
    ) -> AuditRecord:
        record = AuditRecord(
            run_id=run_id,
            event_type=event_type,
            actor=actor,
            entity_type=entity_type,
            entity_id=entity_id,
            message=message,
            details=details or {},
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list(self, run_id: str | None = None, limit: int = 100) -> list[AuditRecord]:
        stmt = select(AuditRecord)
        if run_id:
            stmt = stmt.where(AuditRecord.run_id == run_id)
        stmt = stmt.order_by(AuditRecord.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt))
