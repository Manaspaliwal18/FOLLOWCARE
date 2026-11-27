from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class PatientResponse(Base):
    __tablename__ = "patient_responses"

    id = Column(String(32), primary_key=True, index=True)
    follow_up_id = Column(String(32), ForeignKey("follow_ups.id", ondelete="CASCADE"), nullable=False, index=True)
    message_log_id = Column(String(32), ForeignKey("message_logs.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Types: VISIT_CONFIRMED, CALLBACK_REQUESTED, RESCHEDULE_REQUESTED, ALREADY_VISITED, STOP_OPT_OUT, UNCLEAR
    response_type = Column(String(32), nullable=False, index=True)
    raw_response_text = Column(Text, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    follow_up = relationship("FollowUp", back_populates="responses")
    message = relationship("MessageLog", back_populates="responses")
