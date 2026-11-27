from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class ConsentBase(BaseModel):
    channel: str = "WHATSAPP"
    consent_status: str = "GRANTED"  # GRANTED, REVOKED

class ConsentCreate(ConsentBase):
    pass

class ConsentUpdate(BaseModel):
    consent_status: str

class ConsentResponse(ConsentBase):
    id: int
    patient_id: str
    consent_given_at: datetime
    consent_revoked_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
