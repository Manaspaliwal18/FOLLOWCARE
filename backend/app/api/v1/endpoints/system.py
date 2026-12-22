import os
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.timezone import get_hospital_now, get_hospital_today, is_within_send_window
from app.core.backup import BackupManager
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

class RestoreRequest(BaseModel):
    filename: str

class SystemStatusResponse(BaseModel):
    hospital_name: str
    hospital_timezone: str
    hospital_current_time: str
    hospital_today: str
    is_send_window_active: bool
    offline_mode: bool
    quiet_hours_start: int
    quiet_hours_end: int
    backup_count: int

@router.get("/status", response_model=SystemStatusResponse)
def get_system_status(
    current_user: User = Depends(get_current_user)
):
    now_ist = get_hospital_now()
    backups = BackupManager.list_backups()
    return SystemStatusResponse(
        hospital_name=settings.HOSPITAL_NAME,
        hospital_timezone=settings.HOSPITAL_TIMEZONE,
        hospital_current_time=now_ist.strftime("%Y-%m-%d %H:%M:%S %Z"),
        hospital_today=str(get_hospital_today()),
        is_send_window_active=is_within_send_window(),
        offline_mode=settings.OFFLINE_MODE,
        quiet_hours_start=settings.QUIET_HOURS_START,
        quiet_hours_end=settings.QUIET_HOURS_END,
        backup_count=len(backups)
    )

@router.post("/backup")
def create_database_backup(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can create database backups.")
    try:
        return BackupManager.create_backup()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Backup creation failed: {str(e)}"
        )

@router.get("/backups")
def list_database_backups(
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can view database backups.")
    return BackupManager.list_backups()

@router.post("/restore")
def restore_database_backup(
    payload: RestoreRequest,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can restore database backups."
        )
    try:
        return BackupManager.restore_backup(backup_filename=payload.filename)
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Restore failed: {str(e)}"
        )
