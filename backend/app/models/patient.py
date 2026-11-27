from datetime import datetime, date
from sqlalchemy import Column, String, Date, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base

class Patient(Base):
    __tablename__ = "patients"

    id = Column(String(32), primary_key=True, index=True)
    full_name = Column(String(128), nullable=False)
    phone_number = Column(String(20), nullable=False, index=True)
    doctor_name = Column(String(128), nullable=False)
    department = Column(String(64), nullable=False)
    hospital_branch = Column(String(64), default="Main Branch", nullable=False)
    visit_date = Column(Date, default=date.today, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    consents = relationship("CommunicationConsent", back_populates="patient", cascade="all, delete-orphan")
    follow_ups = relationship("FollowUp", back_populates="patient", cascade="all, delete-orphan")
