from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.dashboard import (
    ActivityItem,
    CategoryDistributionItem,
    DashboardStats,
    TopComponentItem,
    TrendItem,
)
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)) -> DashboardStats:
    return dashboard_service.get_stats(db)


@router.get("/top-components", response_model=list[TopComponentItem])
def get_top_components(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[TopComponentItem]:
    return dashboard_service.get_top_components(db, limit=limit)


@router.get("/categories", response_model=list[CategoryDistributionItem])
def get_category_distribution(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[CategoryDistributionItem]:
    return dashboard_service.get_category_distribution(db, limit=limit)


@router.get("/trend", response_model=list[TrendItem])
def get_component_trend(db: Session = Depends(get_db)) -> list[TrendItem]:
    return dashboard_service.get_component_trend(db)


@router.get("/activities", response_model=list[ActivityItem])
def get_recent_activities(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[ActivityItem]:
    return dashboard_service.get_recent_activities(db, limit=limit)
