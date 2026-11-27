from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class PatientResponseBase(BaseModel):
    follow_up_id: str
    message_log_id: Optional[str] = None
    response_type: str
    raw_response_text: str

class PatientResponseCreate(PatientResponseBase):
    pass

class PatientResponseItem(PatientResponseBase):
    id: str
    received_at: datetime

    model_config = ConfigDict(from_attributes=True)
