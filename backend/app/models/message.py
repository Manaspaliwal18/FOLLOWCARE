from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(String(36), primary_key=True, index=True)
    follow_up_id = Column(String(36), ForeignKey("follow_ups.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(32), default="WHATSAPP", nullable=False)

    # Idempotency key prevents duplicate messages for the same follow-up and reminder rule
    idempotency_key = Column(String(128), unique=True, nullable=False, index=True)
    template_code = Column(String(64), nullable=False)
    message_content = Column(Text, nullable=False)

    # Delivery status: QUEUED, PENDING_NETWORK, SENT, DELIVERED, READ, FAILED
    delivery_status = Column(String(32), default="SENT", nullable=False, index=True)
    error_detail = Column(Text, nullable=True)

    # Outbox & Offline Queue Engine
    is_offline_queued = Column(Boolean, default=False, nullable=False)
    queue_reason = Column(String(64), nullable=True)  # "QUIET_HOURS", "OFFLINE_MODE", "NETWORK_ERROR"
    retry_count = Column(Integer, default=0, nullable=False)
    next_retry_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    # Relationships
    follow_up = relationship("FollowUp", back_populates="messages")
    responses = relationship("PatientResponse", back_populates="message")
