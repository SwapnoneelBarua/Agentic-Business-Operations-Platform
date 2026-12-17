"""Workflow orchestration service."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.agents.graph import build_graph
from app.core.logging import get_logger, log_event
from app.db.models import WorkflowRun
from app.db.repositories import AuditRepository, WorkflowRepository
from app.integrations.llm.factory import create_llm_client
from app.integrations.llm.providers import LLMClient

logger = get_logger(__name__)

_UNSET = object()


class WorkflowService:
    def __init__(self, db: Session, *, llm: LLMClient | None | object = _UNSET) -> None:
        self.db = db
        self.repo = WorkflowRepository(db)
        self.audit = AuditRepository(db)
        # llm=None explicitly disables the LLM; omitting llm uses configured provider.
        self.llm = llm

    def start(self, user_request: str, *, run_id: str | None = None) -> WorkflowRun:
        run_id = run_id or uuid.uuid4().hex[:16]
        run = self.repo.create(run_id, user_request)
        self.audit.record(
            "workflow_started",
            run_id=run_id,
            actor="user",
            entity_type="workflow",
            entity_id=run_id,
            message="Workflow started",
        )
        return self.execute(run)

    def execute(self, run: WorkflowRun) -> WorkflowRun:
        if self.llm is _UNSET:
            llm = create_llm_client()
        else:
            llm = self.llm  # type: ignore[assignment]
        graph = build_graph(self.db, llm=llm)
        initial = {
            "run_id": run.run_id,
            "user_request": run.user_request,
            "steps": [],
            "errors": [],
            "tool_calls": [],
            "tool_results": {},
            "llm_used": False,
        }
        try:
            final = graph.invoke(initial)
        except Exception as exc:  # noqa: BLE001 - persist failure for visibility
            log_event(logger, "workflow_failed", run_id=run.run_id, error=str(exc))
            self.audit.record(
                "workflow_failed",
                run_id=run.run_id,
                entity_type="workflow",
                entity_id=run.run_id,
                message=str(exc),
            )
            return self.repo.mark_completed(run, "failed", error=str(exc))

        approval_id = final.get("approval_id")
        if approval_id:
            status = "awaiting_approval"
        elif final.get("errors") and not final.get("verification", {}).get("valid", False):
            status = "failed"
        else:
            status = "completed"

        error_text = "; ".join(final.get("errors") or [])
        run = self.repo.update(
            run,
            status=status,
            intent=final.get("intent", ""),
            plan=final.get("plan", []),
            steps=final.get("steps", []),
            tool_calls=final.get("tool_calls", []),
            tool_results=final.get("tool_results", {}),
            report=final.get("final_response", ""),
            email_drafts=final.get("email_drafts", []),
            approval_id=approval_id,
            error=error_text if status == "failed" else "",
        )
        self.repo.mark_completed(run, status, error=error_text if status == "failed" else "")
        self.audit.record(
            "workflow_completed" if status != "failed" else "workflow_failed",
            run_id=run.run_id,
            entity_type="workflow",
            entity_id=run.run_id,
            message=f"Workflow finished with status {status}",
            details={"intent": run.intent, "approval_id": approval_id},
        )
        log_event(logger, "workflow_finished", run_id=run.run_id, status=status)
        return run
