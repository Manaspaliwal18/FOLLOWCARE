from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class CommunicationConsent(Base):
    __tablename__ = "communication_consents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(32), default="WHATSAPP", nullable=False)
    consent_status = Column(String(32), default="GRANTED", nullable=False)  # GRANTED, REVOKED
    consent_given_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    consent_revoked_at = Column(DateTime, nullable=True)
    
    # Audit & Compliance evidence
    source = Column(String(64), default="REGISTRATION", nullable=False)  # "REGISTRATION", "PATIENT_INBOUND", "STAFF_OVERRIDE"
    recorded_by_user_id = Column(String(36), nullable=True)
    reason = Column(String(255), nullable=True)

    __table_args__ = (
        UniqueConstraint("patient_id", "channel", name="uq_patient_channel_consent"),
    )

    # Relationships
    patient = relationship("Patient", back_populates="consents")
