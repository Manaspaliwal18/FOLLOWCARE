import uuid
from datetime import datetime, date
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.message import MessageLog
from app.models.followup import FollowUp
from app.models.consent import CommunicationConsent
from app.services.channels.whatsapp_simulator import WhatsAppSimulator
from app.services.audit_service import AuditService

def generate_message_id() -> str:
    year = datetime.utcnow().year
    return f"MSG-{year}-{uuid.uuid4().hex[:6].upper()}"

class NotificationService:
    @staticmethod
    def send_followup_reminder(
        db: Session,
        follow_up: FollowUp,
        rule_code: str = "DUE_DATE",
        target_date: Optional[date] = None,
        is_manual: bool = False
    ) -> Tuple[Optional[MessageLog], str]:
        """
        Sends a simulated WhatsApp reminder.
        Guaranteed safe against concurrent duplicate key crashes.
        """
        if not target_date:
            target_date = follow_up.prescribed_followup_date

        # Guard: Cannot send reminders for inactive/completed/cancelled events
        if follow_up.status in ["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"]:
            return None, f"INVALID_STATUS_{follow_up.status}"

        patient = follow_up.patient
        if not patient:
            return None, "PATIENT_NOT_FOUND"

        # Step 1: Consent Verification
        consent = db.query(CommunicationConsent).filter(
            CommunicationConsent.patient_id == patient.id,
            CommunicationConsent.channel == "WHATSAPP"
        ).first()

        if not consent:
            return None, "NO_CONSENT_RECORD"

        if consent.consent_status != "GRANTED":
            return None, "OPTED_OUT_OR_REVOKED"

        # Step 2: Idempotency Check
        idempotency_key = WhatsAppSimulator.generate_idempotency_key(
            follow_up_id=follow_up.id,
            rule_code=rule_code,
            target_date=target_date
        )

        existing_msg = db.query(MessageLog).filter(
            MessageLog.idempotency_key == idempotency_key
        ).first()

        if existing_msg:
            return existing_msg, "ALREADY_SENT_IDEMPOTENT"

        # Step 3: Render Message Content
        content = WhatsAppSimulator.render_reminder_template(
            patient_name=patient.full_name,
            doctor_name=follow_up.doctor_name,
            follow_up_date=follow_up.prescribed_followup_date
        )

        # Step 4: Dispatch (Atomic with collision catch)
        msg_id = generate_message_id()
        message_log = MessageLog(
            id=msg_id,
            follow_up_id=follow_up.id,
            channel="WHATSAPP",
            idempotency_key=idempotency_key,
            template_code="FOLLOWUP_DUE_REMINDER",
            message_content=content,
            delivery_status="DELIVERED",
            sent_at=datetime.utcnow()
        )
        db.add(message_log)

        # Update stage flags
        if rule_code == "DUE_TOMORROW":
            follow_up.reminder_t1_sent = True
        elif rule_code in ["DUE_TODAY", "DUE_DATE"]:
            follow_up.reminder_t0_sent = True

        if follow_up.status == "PENDING":
            follow_up.status = "REMINDER_SENT"

        follow_up.updated_at = datetime.utcnow()

        try:
            db.commit()
            return message_log, "SENT_SUCCESSFULLY"
        except IntegrityError:
            db.rollback()
            # In concurrent race condition, another thread already committed this idempotency key
            existing = db.query(MessageLog).filter(MessageLog.idempotency_key == idempotency_key).first()
            if existing:
                return existing, "ALREADY_SENT_IDEMPOTENT"
            raise
