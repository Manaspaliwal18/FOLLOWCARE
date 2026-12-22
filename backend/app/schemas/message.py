from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class MessageLogBase(BaseModel):
    follow_up_id: str
    channel: str = "WHATSAPP"
    template_code: str
    message_content: str
    delivery_status: str = "SENT"
    error_detail: Optional[str] = None

class MessageLogCreate(MessageLogBase):
    idempotency_key: str

class MessageLogResponse(MessageLogBase):
    id: str
    idempotency_key: str
    is_offline_queued: bool = False
    queue_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
