import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.followup import FollowUp, VALID_FOLLOWUP_STATUSES
from app.models.patient import Patient
from app.schemas.followup import FollowUpCreate, FollowUpUpdate
from app.services.audit_service import AuditService

def generate_followup_id() -> str:
    year = datetime.utcnow().year
    return f"FLW-{year}-{uuid.uuid4().hex[:6].upper()}"

class FollowUpService:
    @staticmethod
    def create_followup(
        db: Session,
        followup_in: FollowUpCreate,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> FollowUp:
        patient = db.query(Patient).filter(Patient.id == followup_in.patient_id).first()
        if not patient:
            raise ValueError(f"Patient with ID '{followup_in.patient_id}' not found.")

        # Business rule: follow-up date should be today or in the future
        if followup_in.prescribed_followup_date < date.today():
            raise ValueError("Prescribed follow-up date cannot be in the past.")

        followup_id = generate_followup_id()

        db_followup = FollowUp(
            id=followup_id,
            patient_id=followup_in.patient_id,
            doctor_name=followup_in.doctor_name.strip(),
            department=followup_in.department.strip(),
            visit_date=followup_in.visit_date or patient.visit_date or date.today(),
            prescribed_followup_date=followup_in.prescribed_followup_date,
            status="PENDING",
            reminder_t1_sent=False,
            reminder_t0_sent=False,
            manual_call_avoided=False,
            internal_notes=followup_in.internal_notes,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(db_followup)

        AuditService.log_event(
            db=db,
            action="FOLLOWUP_CREATED",
            entity_type="FOLLOW_UP",
            entity_id=db_followup.id,
            details={
                "patient_id": db_followup.patient_id,
                "doctor": db_followup.doctor_name,
                "prescribed_date": str(db_followup.prescribed_followup_date)
            },
            user_id=user_id,
            user_email=user_email
        )

        db.commit()
        db.refresh(db_followup)
        return db_followup

    @staticmethod
    def get_followup(db: Session, followup_id: str) -> Optional[FollowUp]:
        return db.query(FollowUp).filter(FollowUp.id == followup_id).first()

    @staticmethod
    def list_followups(
        db: Session,
        patient_id: Optional[str] = None,
        status: Optional[str] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        doctor: Optional[str] = None,
        department: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[FollowUp]:
        query = db.query(FollowUp)
        if patient_id:
            query = query.filter(FollowUp.patient_id == patient_id)
        if status:
            query = query.filter(FollowUp.status == status)
        if from_date:
            query = query.filter(FollowUp.prescribed_followup_date >= from_date)
        if to_date:
            query = query.filter(FollowUp.prescribed_followup_date <= to_date)
        if doctor:
            escaped_doc = doctor.strip().replace("%", "\\%").replace("_", "\\_")
            query = query.filter(FollowUp.doctor_name.ilike(f"%{escaped_doc}%"))
        if department:
            query = query.filter(FollowUp.department == department)
        return query.order_by(FollowUp.prescribed_followup_date.asc()).offset(skip).limit(limit).all()

    @staticmethod
    def update_followup(
        db: Session,
        followup_id: str,
        followup_update: FollowUpUpdate,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> Optional[FollowUp]:
        db_followup = db.query(FollowUp).filter(FollowUp.id == followup_id).first()
        if not db_followup:
            return None

        update_data = followup_update.model_dump(exclude_unset=True)

        # Enforce valid state machine transitions
        if "status" in update_data and update_data["status"]:
            next_status = update_data["status"]
            if next_status not in VALID_FOLLOWUP_STATUSES:
                raise ValueError(f"Invalid status '{next_status}'. Must be one of {sorted(VALID_FOLLOWUP_STATUSES)}")

        old_values = {k: str(getattr(db_followup, k)) for k in update_data.keys()}
        for key, value in update_data.items():
            setattr(db_followup, key, value)
        
        db_followup.updated_at = datetime.utcnow()

        AuditService.log_event(
            db=db,
            action="FOLLOWUP_UPDATED",
            entity_type="FOLLOW_UP",
            entity_id=db_followup.id,
            details={"old": old_values, "new": update_data},
            user_id=user_id,
            user_email=user_email
        )

        db.commit()
        db.refresh(db_followup)
        return db_followup

    @staticmethod
    def reschedule_followup(
        db: Session,
        followup_id: str,
        new_prescribed_date: date,
        reason: Optional[str] = None,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> FollowUp:
        original = db.query(FollowUp).filter(FollowUp.id == followup_id).first()
        if not original:
            raise ValueError(f"Follow-up with ID '{followup_id}' not found.")

        if original.status in ["CANCELLED", "COMPLETED", "RESCHEDULED"]:
            raise ValueError(f"Cannot reschedule follow-up in '{original.status}' state.")

        if new_prescribed_date < date.today():
            raise ValueError("New follow-up date cannot be in the past.")

        new_flw_id = generate_followup_id()
        new_followup = FollowUp(
            id=new_flw_id,
            patient_id=original.patient_id,
            doctor_name=original.doctor_name,
            department=original.department,
            visit_date=original.visit_date,
            prescribed_followup_date=new_prescribed_date,
            status="PENDING",
            reminder_t1_sent=False,
            reminder_t0_sent=False,
            manual_call_avoided=False,
            internal_notes=f"Rescheduled from {original.id}. Reason: {reason or 'Patient reschedule request'}",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(new_followup)
        db.flush()

        original.status = "RESCHEDULED"
        original.rescheduled_to_id = new_followup.id
        original.updated_at = datetime.utcnow()

        AuditService.log_event(
            db=db,
            action="FOLLOWUP_RESCHEDULED",
            entity_type="FOLLOW_UP",
            entity_id=original.id,
            details={
                "original_date": str(original.prescribed_followup_date),
                "new_date": str(new_prescribed_date),
                "new_followup_id": new_followup.id,
                "reason": reason
            },
            user_id=user_id,
            user_email=user_email
        )

        db.commit()
        db.refresh(new_followup)
        return new_followup
