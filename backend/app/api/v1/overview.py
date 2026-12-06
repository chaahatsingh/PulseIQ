from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud.topic import get_all_topics
from app.db.dependencies import get_db
from app.schemas.overview import DashboardResponse, ModuleOverview
from app.services.overview import build_dashboard, build_module_overview

router = APIRouter(tags=["overview"])


@router.get("/modules/{category}", response_model=ModuleOverview)
def module_overview_endpoint(
    category: str,
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    topics = get_all_topics(db, category=category)
    if not topics:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No topics in this category")
    return build_module_overview(db, category, topics, days)


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard_endpoint(days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    return build_dashboard(db, days)
