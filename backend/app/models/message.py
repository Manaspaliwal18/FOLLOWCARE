from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(String(32), primary_key=True, index=True)
    follow_up_id = Column(String(32), ForeignKey("follow_ups.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(32), default="WHATSAPP", nullable=False)
    
    # Idempotency key prevents duplicate messages for the same follow-up and reminder rule
    idempotency_key = Column(String(128), unique=True, nullable=False, index=True)
    template_code = Column(String(64), nullable=False)
    message_content = Column(Text, nullable=False)
    
    # Delivery status: QUEUED, SENT, DELIVERED, READ, FAILED
    delivery_status = Column(String(32), default="SENT", nullable=False)
    error_detail = Column(Text, nullable=True)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    follow_up = relationship("FollowUp", back_populates="messages")
    responses = relationship("PatientResponse", back_populates="message")
