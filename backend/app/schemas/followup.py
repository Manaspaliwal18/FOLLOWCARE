from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

class FollowUpBase(BaseModel):
    doctor_name: str = Field(..., min_length=2, max_length=128)
    department: str = Field(..., min_length=2, max_length=64)
    visit_date: Optional[date] = None
    prescribed_followup_date: date
    internal_notes: Optional[str] = None

class FollowUpCreate(FollowUpBase):
    patient_id: str

class FollowUpUpdate(BaseModel):
    doctor_name: Optional[str] = None
    department: Optional[str] = None
    prescribed_followup_date: Optional[date] = None
    internal_notes: Optional[str] = None
    status: Optional[str] = None
    manual_call_avoided: Optional[bool] = None

class FollowUpResponse(FollowUpBase):
    id: str
    patient_id: str
    visit_date: date
    status: str
    manual_call_avoided: bool
    attendance_status: Optional[str] = "PENDING"
    checked_in_at: Optional[datetime] = None
    checked_in_by_user_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class FollowUpDetail(FollowUpResponse):
    patient_consent_status: Optional[str] = "GRANTED"
    message_count: int = 0
    response_count: int = 0
    callback_count: int = 0
