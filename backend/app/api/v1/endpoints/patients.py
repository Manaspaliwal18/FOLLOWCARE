from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.patient import PatientCreate, PatientUpdate, PatientResponse, PatientDetail
from app.schemas.consent import ConsentResponse
from app.services.patient_service import PatientService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

class ConsentChangeRequest(BaseModel):
    consent_status: str  # GRANTED, REVOKED
    reason: str
    channel: str = "WHATSAPP"

@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def register_patient(
    patient_in: PatientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return PatientService.create_patient(
            db=db,
            patient_in=patient_in,
            user_id=current_user.id,
            user_email=current_user.email
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient_info(
    patient_id: str,
    patient_update: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        patient = PatientService.update_patient(
            db=db,
            patient_id=patient_id,
            patient_update=patient_update,
            user_id=current_user.id,
            user_email=current_user.email
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Patient '{patient_id}' not found")
    return patient

@router.get("", response_model=List[PatientResponse])
def list_patients(
    search: Optional[str] = Query(None, description="Search by name, phone, or ID"),
    department: Optional[str] = Query(None, description="Filter by department"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return PatientService.list_patients(
        db=db, search=search, department=department, skip=skip, limit=limit
    )

@router.get("/{patient_id}", response_model=PatientDetail)
def get_patient(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = PatientService.get_patient(db=db, patient_id=patient_id)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID '{patient_id}' not found"
        )
    return PatientDetail(
        id=patient.id,
        full_name=patient.full_name,
        phone_number=patient.phone_number,
        doctor_name=patient.doctor_name,
        department=patient.department,
        hospital_branch=patient.hospital_branch,
        visit_date=patient.visit_date,
        created_at=patient.created_at,
        updated_at=patient.updated_at,
        consents=[ConsentResponse.model_validate(c) for c in patient.consents],
        follow_up_count=len(patient.follow_ups)
    )

@router.patch("/{patient_id}/consent", response_model=ConsentResponse)
def update_patient_consent(
    patient_id: str,
    consent_req: ConsentChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    patient = PatientService.get_patient(db=db, patient_id=patient_id)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID '{patient_id}' not found"
        )

    try:
        updated_consent = PatientService.update_consent(
            db=db,
            patient_id=patient_id,
            channel=consent_req.channel,
            consent_status=consent_req.consent_status,
            source="STAFF_OVERRIDE",
            reason=consent_req.reason,
            user_id=current_user.id,
            user_email=current_user.email
        )
        return updated_consent
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
