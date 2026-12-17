"""Health and status API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.integrations.llm.factory import check_llm_status

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/details")
def health_details(db: Session = Depends(get_db)) -> dict:
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "database": {"connected": db_ok, "url_scheme": settings.database_url.split(":", 1)[0]},
        "llm": check_llm_status(),
    }


@router.get("/llm/status")
def llm_status() -> dict:
    return check_llm_status()
