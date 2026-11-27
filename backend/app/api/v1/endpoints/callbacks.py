from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.callback import CallbackTaskResponse, CallbackTaskUpdate
from app.services.callback_service import CallbackService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

def enrich_callback_response(task) -> CallbackTaskResponse:
    flw = task.follow_up
    patient = flw.patient if flw else None
    return CallbackTaskResponse(
        id=task.id,
        follow_up_id=task.follow_up_id,
        callback_reason=task.callback_reason,
        status=task.status,
        assigned_staff=task.assigned_staff,
        staff_notes=task.staff_notes,
        resolution_outcome=task.resolution_outcome,
        created_at=task.created_at,
        resolved_at=task.resolved_at,
        patient_name=patient.full_name if patient else None,
        patient_phone=patient.phone_number if patient else None,
        doctor_name=flw.doctor_name if flw else None,
        prescribed_followup_date=flw.prescribed_followup_date.isoformat() if flw else None
    )

@router.get("", response_model=List[CallbackTaskResponse])
def list_callbacks(
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_staff: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tasks = CallbackService.list_tasks(
        db=db, status=status_filter, assigned_staff=assigned_staff, skip=skip, limit=limit
    )
    return [enrich_callback_response(t) for t in tasks]

@router.patch("/{callback_id}", response_model=CallbackTaskResponse)
def update_callback(
    callback_id: str,
    update_in: CallbackTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        task = CallbackService.update_task(
            db=db,
            task_id=callback_id,
            update_in=update_in,
            new_prescribed_date=update_in.new_prescribed_date,
            user_id=current_user.id,
            user_email=current_user.email
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Callback task with ID '{callback_id}' not found"
        )
    return enrich_callback_response(task)
