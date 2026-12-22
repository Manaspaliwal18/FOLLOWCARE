import json
from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.config import SystemConfig
from app.models.user import User
from app.schemas.config import SchedulerRunSummary, ReminderRulesConfig
from app.services.scheduler_service import SchedulerService
from app.api.deps import get_current_user

router = APIRouter()

CONFIG_KEY = "REMINDER_RULES"

@router.post("/run-now", response_model=SchedulerRunSummary)
def run_scheduler_now(
    target_date: Optional[date] = Query(None, description="Target date to evaluate (default: today)"),
    remind_due_today: Optional[bool] = Query(None),
    remind_day_before: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Executes the follow-up reminder scheduler immediately.
    Guaranteed safe, idempotent, and resilient.
    """
    return SchedulerService.run_scheduler(
        db=db,
        target_date=target_date,
        remind_due_today=remind_due_today,
        remind_day_before=remind_day_before
    )

@router.get("/config", response_model=ReminderRulesConfig)
def get_scheduler_config(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cfg_row = db.query(SystemConfig).filter(SystemConfig.key == CONFIG_KEY).first()
    if cfg_row:
        try:
            data = json.loads(cfg_row.value_json)
            return ReminderRulesConfig(**data)
        except Exception:
            pass

    return ReminderRulesConfig(
        remind_on_due_date=True,
        remind_one_day_before=True,
        interval_hours=24,
        active=True
    )

@router.put("/config", response_model=ReminderRulesConfig)
def update_scheduler_config(
    config_in: ReminderRulesConfig,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can change scheduler settings.")
    cfg_row = db.query(SystemConfig).filter(SystemConfig.key == CONFIG_KEY).first()
    if not cfg_row:
        cfg_row = SystemConfig(
            key=CONFIG_KEY,
            value_json=json.dumps(config_in.model_dump()),
            updated_at=datetime.utcnow()
        )
        db.add(cfg_row)
    else:
        cfg_row.value_json = json.dumps(config_in.model_dump())
        cfg_row.updated_at = datetime.utcnow()

    db.commit()
    return config_in
