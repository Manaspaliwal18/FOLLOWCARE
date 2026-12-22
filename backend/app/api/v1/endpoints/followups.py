from typing import List, Optional
from datetime import date
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.followup import FollowUpCreate, FollowUpUpdate, FollowUpResponse, FollowUpDetail
from app.services.followup_service import FollowUpService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

class RescheduleRequest(BaseModel):
    new_prescribed_date: date
    reason: Optional[str] = None

class NoShowRequest(BaseModel):
    reason: Optional[str] = None

def enrich_followup_response(flw) -> FollowUpResponse:
    return FollowUpResponse(
        id=flw.id,
        patient_id=flw.patient_id,
        doctor_name=flw.doctor_name,
        department=flw.department,
        visit_date=flw.visit_date,
        prescribed_followup_date=flw.prescribed_followup_date,
        status=flw.status,
        manual_call_avoided=flw.manual_call_avoided,
        attendance_status=flw.attendance_status,
        checked_in_at=flw.checked_in_at,
        checked_in_by_user_id=flw.checked_in_by_user_id,
        internal_notes=flw.internal_notes,
        created_at=flw.created_at,
        updated_at=flw.updated_at,
        patient_name=flw.patient.full_name if flw.patient else None,
        patient_phone=flw.patient.phone_number if flw.patient else None
    )

@router.post("", response_model=FollowUpResponse, status_code=status.HTTP_201_CREATED)
def create_followup(
    followup_in: FollowUpCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        flw = FollowUpService.create_followup(
            db=db,
            followup_in=followup_in,
            user_id=current_user.id,
            user_email=current_user.email
        )
        return enrich_followup_response(flw)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{followup_id}/reschedule", response_model=FollowUpResponse)
def reschedule_followup_endpoint(
    followup_id: str,
    reschedule_in: RescheduleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        new_flw = FollowUpService.reschedule_followup(
            db=db,
            followup_id=followup_id,
            new_prescribed_date=reschedule_in.new_prescribed_date,
            reason=reschedule_in.reason,
            user_id=current_user.id,
            user_email=current_user.email
        )
        return enrich_followup_response(new_flw)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("", response_model=List[FollowUpResponse])
def list_followups(
    patient_id: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    doctor: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    items = FollowUpService.list_followups(
        db=db,
        patient_id=patient_id,
        status=status_filter,
        from_date=from_date,
        to_date=to_date,
        doctor=doctor,
        department=department,
        skip=skip,
        limit=limit
    )
    return [enrich_followup_response(item) for item in items]

@router.get("/{followup_id}", response_model=FollowUpDetail)
def get_followup(
    followup_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    flw = FollowUpService.get_followup(db=db, followup_id=followup_id)
    if not flw:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Follow-up with ID '{followup_id}' not found"
        )
    
    consent_status = "NOT_FOUND"
    if flw.patient and flw.patient.consents:
        consent_status = flw.patient.consents[0].consent_status

    return FollowUpDetail(
        id=flw.id,
        patient_id=flw.patient_id,
        doctor_name=flw.doctor_name,
        department=flw.department,
        visit_date=flw.visit_date,
        prescribed_followup_date=flw.prescribed_followup_date,
        status=flw.status,
        manual_call_avoided=flw.manual_call_avoided,
        internal_notes=flw.internal_notes,
        created_at=flw.created_at,
        updated_at=flw.updated_at,
        patient_name=flw.patient.full_name if flw.patient else None,
        patient_phone=flw.patient.phone_number if flw.patient else None,
        patient_consent_status=consent_status,
        message_count=len(flw.messages),
        response_count=len(flw.responses),
        callback_count=len(flw.callbacks)
    )

@router.patch("/{followup_id}", response_model=FollowUpResponse)
def update_followup(
    followup_id: str,
    update_in: FollowUpUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        flw = FollowUpService.update_followup(
            db=db,
            followup_id=followup_id,
            followup_update=update_in,
            user_id=current_user.id,
            user_email=current_user.email
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not flw:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Follow-up with ID '{followup_id}' not found"
        )
    return enrich_followup_response(flw)

@router.post("/{followup_id}/check-in", response_model=FollowUpResponse)
def check_in_followup(
    followup_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        flw = FollowUpService.check_in_patient(
            db=db,
            followup_id=followup_id,
            user_id=current_user.id,
            user_email=current_user.email
        )
        return enrich_followup_response(flw)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{followup_id}/no-show", response_model=FollowUpResponse)
def mark_followup_no_show(
    followup_id: str,
    payload: Optional[NoShowRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        reason = payload.reason if payload else None
        flw = FollowUpService.mark_no_show(
            db=db,
            followup_id=followup_id,
            reason=reason,
            user_id=current_user.id,
            user_email=current_user.email
        )
        return enrich_followup_response(flw)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
