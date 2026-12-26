import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    return readiness_check(db)


@router.get("/health/live", response_model=HealthResponse)
def liveness_check() -> HealthResponse:
    return HealthResponse(status="ok", database="skipped")


@router.get("/health/ready", response_model=HealthResponse)
def readiness_check(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"status": "unhealthy", "database": "unreachable"},
        ) from exc
    uploads = get_settings().uploads_dir
    if not uploads.exists() or not os.access(uploads, os.W_OK):
        raise HTTPException(
            status_code=503,
            detail={"status": "unhealthy", "storage": "not_writable"},
        )
    return HealthResponse(status="ok", database="connected")
