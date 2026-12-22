from datetime import datetime, date
from sqlalchemy import Column, String, Date, DateTime, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.core.database import Base

VALID_FOLLOWUP_STATUSES = {
    "PENDING",
    "REMINDER_SENT",
    "CONFIRMED",
    "CALLBACK_REQUESTED",
    "RESCHEDULE_REQUESTED",
    "RESCHEDULED",
    "PENDING_STAFF_VERIFICATION",
    "CHECKED_IN",
    "NO_SHOW",
    "COMPLETED",
    "CANCELLED",
}

class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(String(36), primary_key=True, index=True)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_name = Column(String(128), nullable=False)
    department = Column(String(64), nullable=False)
    visit_date = Column(Date, default=date.today, nullable=False)
    prescribed_followup_date = Column(Date, nullable=False, index=True)
    
    # State Machine Status
    status = Column(String(32), default="PENDING", nullable=False, index=True)
    
    # Granular stage tracking: ensures Day-before reminder does NOT block Due-day reminder!
    reminder_t1_sent = Column(Boolean, default=False, nullable=False)
    reminder_t0_sent = Column(Boolean, default=False, nullable=False)
    
    # Reschedule traceability
    rescheduled_to_id = Column(String(36), ForeignKey("follow_ups.id", ondelete="SET NULL"), nullable=True)

    # Actual physical hospital attendance tracking (distinguished from patient response)
    attendance_status = Column(String(32), default="PENDING", nullable=False)  # "PENDING", "ATTENDED", "NO_SHOW"
    checked_in_at = Column(DateTime, nullable=True)
    checked_in_by_user_id = Column(String(36), nullable=True)

    # Strictly counted when patient confirms or staff marks verified without phone call
    manual_call_avoided = Column(Boolean, default=False, nullable=False)
    internal_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_followup_date_status", "prescribed_followup_date", "status"),
    )

    # Relationships
    patient = relationship("Patient", back_populates="follow_ups")
    messages = relationship("MessageLog", back_populates="follow_up", cascade="all, delete-orphan")
    responses = relationship("PatientResponse", back_populates="follow_up", cascade="all, delete-orphan")
    callbacks = relationship("CallbackTask", back_populates="follow_up", cascade="all, delete-orphan")
