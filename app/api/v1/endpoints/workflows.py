"""Workflow API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import require_api_key
from app.db.session import get_db
from app.schemas.workflow import WorkflowRequest, WorkflowRunOut, WorkflowRunSummary
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflows", dependencies=[Depends(require_api_key)])


@router.post("", response_model=WorkflowRunOut)
def run_workflow(payload: WorkflowRequest, db: Session = Depends(get_db)):
    return WorkflowService(db).start(payload.request)


@router.get("", response_model=list[WorkflowRunSummary])
def list_workflows(
    limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)
):
    return WorkflowService(db).repo.list(limit=limit)


@router.get("/{run_id}", response_model=WorkflowRunOut)
def get_workflow(run_id: str, db: Session = Depends(get_db)):
    run = WorkflowService(db).repo.get(run_id)
    if run is None:
        raise NotFoundError(f"Workflow not found: {run_id}")
    return run
