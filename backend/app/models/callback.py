from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class CallbackTask(Base):
    __tablename__ = "callback_tasks"

    id = Column(String(32), primary_key=True, index=True)
    follow_up_id = Column(String(32), ForeignKey("follow_ups.id", ondelete="CASCADE"), nullable=False, index=True)
    callback_reason = Column(String(255), nullable=False)
    
    # Status: OPEN, IN_PROGRESS, COMPLETED, CANCELLED
    status = Column(String(32), default="OPEN", nullable=False, index=True)
    assigned_staff = Column(String(128), nullable=True)
    staff_notes = Column(Text, nullable=True)
    resolution_outcome = Column(String(128), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    follow_up = relationship("FollowUp", back_populates="callbacks")
