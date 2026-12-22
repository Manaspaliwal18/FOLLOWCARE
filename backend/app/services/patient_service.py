import re
import uuid
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.patient import Patient
from app.models.consent import CommunicationConsent
from app.schemas.patient import PatientCreate, PatientUpdate
from app.services.audit_service import AuditService
from app.core.timezone import get_hospital_today

def generate_patient_id() -> str:
    year = datetime.utcnow().year
    return f"PAT-{year}-{uuid.uuid4().hex[:6].upper()}"

def normalize_and_validate_phone(phone: str) -> str:
    # Strip whitespace, dashes, parens
    cleaned = re.sub(r"[\s\-\(\)]", "", phone.strip())
    # Must have at least 10 digits and only valid phone characters (+ and digits)
    digits = re.sub(r"[^\d]", "", cleaned)
    if len(digits) < 10 or not re.match(r"^\+?\d{10,15}$", cleaned):
        raise ValueError(f"Invalid phone number '{phone}'. Must be a valid format with at least 10 digits.")
    return cleaned

class PatientService:
    @staticmethod
    def create_patient(
        db: Session,
        patient_in: PatientCreate,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Patient:
        validated_phone = normalize_and_validate_phone(patient_in.phone_number)
        patient_id = generate_patient_id()

        db_patient = Patient(
            id=patient_id,
            full_name=patient_in.full_name.strip(),
            phone_number=validated_phone,
            doctor_name=patient_in.doctor_name.strip(),
            department=patient_in.department.strip(),
            hospital_branch=patient_in.hospital_branch or "Main Branch",
            visit_date=patient_in.visit_date or get_hospital_today(),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(db_patient)

        # Create initial Communication Consent record
        consent_status = "GRANTED" if patient_in.communication_consent else "REVOKED"
        db_consent = CommunicationConsent(
            patient_id=db_patient.id,
            channel="WHATSAPP",
            consent_status=consent_status,
            source="REGISTRATION",
            recorded_by_user_id=user_id,
            reason="Initial patient intake consent status",
            consent_given_at=datetime.utcnow(),
            consent_revoked_at=datetime.utcnow() if consent_status == "REVOKED" else None
        )
        db.add(db_consent)

        # Audit Log
        AuditService.log_event(
            db=db,
            action="PATIENT_REGISTERED",
            entity_type="PATIENT",
            entity_id=db_patient.id,
            details={
                "full_name": db_patient.full_name,
                "phone": db_patient.phone_number,
                "doctor": db_patient.doctor_name,
                "department": db_patient.department,
                "initial_consent": consent_status
            },
            user_id=user_id,
            user_email=user_email,
            ip_address=ip_address
        )

        db.commit()
        db.refresh(db_patient)
        return db_patient

    @staticmethod
    def update_patient(
        db: Session,
        patient_id: str,
        patient_update: PatientUpdate,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Optional[Patient]:
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            return None

        update_data = patient_update.model_dump(exclude_unset=True)
        if "phone_number" in update_data and update_data["phone_number"]:
            update_data["phone_number"] = normalize_and_validate_phone(update_data["phone_number"])

        old_values = {k: getattr(patient, k) for k in update_data.keys()}
        for key, value in update_data.items():
            setattr(patient, key, value)
        
        patient.updated_at = datetime.utcnow()

        AuditService.log_event(
            db=db,
            action="PATIENT_UPDATED",
            entity_type="PATIENT",
            entity_id=patient.id,
            details={"old": old_values, "new": update_data},
            user_id=user_id,
            user_email=user_email,
            ip_address=ip_address
        )

        db.commit()
        db.refresh(patient)
        return patient

    @staticmethod
    def get_patient(db: Session, patient_id: str) -> Optional[Patient]:
        return db.query(Patient).filter(Patient.id == patient_id).first()

    @staticmethod
    def list_patients(
        db: Session,
        search: Optional[str] = None,
        department: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Patient]:
        query = db.query(Patient)
        if search:
            # Escape % and _ to prevent wildcard injection
            escaped_search = search.strip().replace("%", "\\%").replace("_", "\\_")
            search_term = f"%{escaped_search}%"
            query = query.filter(
                or_(
                    Patient.full_name.ilike(search_term),
                    Patient.phone_number.ilike(search_term),
                    Patient.id.ilike(search_term),
                    Patient.doctor_name.ilike(search_term)
                )
            )
        if department:
            query = query.filter(Patient.department == department)
        return query.order_by(Patient.created_at.desc()).offset(skip).limit(limit).all()

    @staticmethod
    def update_consent(
        db: Session,
        patient_id: str,
        channel: str,
        consent_status: str,
        source: str = "STAFF_OVERRIDE",
        reason: Optional[str] = None,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Optional[CommunicationConsent]:
        if channel not in ["WHATSAPP", "SMS"]:
            raise ValueError(f"Invalid communication channel '{channel}'. Allowed: WHATSAPP, SMS")

        if consent_status not in ["GRANTED", "REVOKED"]:
            raise ValueError("Consent status must be GRANTED or REVOKED.")

        consent = db.query(CommunicationConsent).filter(
            CommunicationConsent.patient_id == patient_id,
            CommunicationConsent.channel == channel
        ).first()

        now = datetime.utcnow()
        if not consent:
            consent = CommunicationConsent(
                patient_id=patient_id,
                channel=channel,
                consent_status=consent_status,
                source=source,
                recorded_by_user_id=user_id,
                reason=reason or "Consent recorded",
                consent_given_at=now,
                consent_revoked_at=now if consent_status == "REVOKED" else None
            )
            db.add(consent)
        else:
            old_status = consent.consent_status
            consent.consent_status = consent_status
            consent.source = source
            consent.recorded_by_user_id = user_id
            consent.reason = reason or f"Consent updated from {old_status} to {consent_status}"
            if consent_status == "REVOKED":
                consent.consent_revoked_at = now
            else:
                consent.consent_given_at = now
                consent.consent_revoked_at = None

        AuditService.log_event(
            db=db,
            action="CONSENT_STATUS_CHANGED",
            entity_type="CONSENT",
            entity_id=f"{patient_id}:{channel}",
            details={
                "patient_id": patient_id,
                "channel": channel,
                "new_status": consent_status,
                "source": source,
                "reason": reason
            },
            user_id=user_id,
            user_email=user_email,
            ip_address=ip_address
        )

        db.commit()
        db.refresh(consent)
        return consent
