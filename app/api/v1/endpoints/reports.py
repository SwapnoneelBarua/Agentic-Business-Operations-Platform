"""Report API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.db.session import get_db
from app.schemas.report import ReportOut, ReportRequest
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", dependencies=[Depends(require_api_key)])


@router.get("/analysis")
def report_analysis(db: Session = Depends(get_db)) -> dict:
    return ReportService(db).analysis()


@router.post("/generate", response_model=ReportOut)
def generate_report(payload: ReportRequest, db: Session = Depends(get_db)) -> dict:
    return ReportService(db).generate(
        status=payload.status,
        priority=payload.priority,
        category=payload.category,
        open_only=payload.open_only,
        fmt=payload.format,
    )


@router.get("/generate", response_model=ReportOut)
def generate_report_get(
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    open_only: bool = False,
    format: str = Query(default="markdown", pattern="^(markdown|csv)$"),
    db: Session = Depends(get_db),
) -> dict:
    return ReportService(db).generate(
        status=status,
        priority=priority,
        category=category,
        open_only=open_only,
        fmt=format,
    )
