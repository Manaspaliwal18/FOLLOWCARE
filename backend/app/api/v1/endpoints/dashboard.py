from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.dashboard import DashboardMetricsResponse
from app.services.dashboard_service import DashboardService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

@router.get("/metrics", response_model=DashboardMetricsResponse)
def get_dashboard_metrics(
    department: Optional[str] = Query(None, description="Filter metrics by hospital department"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return DashboardService.get_dashboard_metrics(db=db, department=department)
