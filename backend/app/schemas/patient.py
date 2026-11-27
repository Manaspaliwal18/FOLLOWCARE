from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.consent import ConsentResponse

class PatientBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=128)
    phone_number: str = Field(..., min_length=7, max_length=20)
    doctor_name: str = Field(..., min_length=2, max_length=128)
    department: str = Field(..., min_length=2, max_length=64)
    hospital_branch: Optional[str] = "Main Branch"
    visit_date: Optional[date] = None

class PatientCreate(PatientBase):
    communication_consent: bool = True

class PatientUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    doctor_name: Optional[str] = None
    department: Optional[str] = None
    hospital_branch: Optional[str] = None

class PatientResponse(PatientBase):
    id: str
    visit_date: date
    created_at: datetime
    updated_at: datetime
    consents: List[ConsentResponse] = []

    model_config = ConfigDict(from_attributes=True)

class PatientDetail(PatientResponse):
    follow_up_count: int = 0
