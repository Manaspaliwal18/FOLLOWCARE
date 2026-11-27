from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, ConfigDict

class CallbackTaskBase(BaseModel):
    follow_up_id: str
    callback_reason: str
    status: str = "OPEN"
    assigned_staff: Optional[str] = None
    staff_notes: Optional[str] = None
    resolution_outcome: Optional[str] = None

class CallbackTaskCreate(CallbackTaskBase):
    pass

class CallbackTaskUpdate(BaseModel):
    status: Optional[str] = None
    assigned_staff: Optional[str] = None
    staff_notes: Optional[str] = None
    resolution_outcome: Optional[str] = None
    new_prescribed_date: Optional[date] = None

class CallbackTaskResponse(CallbackTaskBase):
    id: str
    created_at: datetime
    resolved_at: Optional[datetime] = None
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None
    doctor_name: Optional[str] = None
    prescribed_followup_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
