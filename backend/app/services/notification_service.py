import uuid
from datetime import datetime, date
from typing import Optional, Tuple, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.timezone import is_within_send_window, get_hospital_now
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
        is_manual: bool = False,
        enforce_quiet_hours: Optional[bool] = None,
        offline_mode: Optional[bool] = None
    ) -> Tuple[Optional[MessageLog], str]:
        """
        Sends or queues a simulated WhatsApp reminder.
        Respects quiet hours and offline outbox queuing.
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

        # Step 4: Evaluate Quiet Hours and Offline Mode
        if enforce_quiet_hours is None:
            enforce_quiet_hours = settings.ENFORCE_QUIET_HOURS if not is_manual else False
        if offline_mode is None:
            offline_mode = settings.OFFLINE_MODE

        now_utc = datetime.utcnow()
        msg_id = generate_message_id()

        if enforce_quiet_hours and not is_within_send_window():
            delivery_status = "QUEUED"
            is_offline_queued = True
            queue_reason = "QUIET_HOURS"
            sent_at = None
            delivered_at = None
            outcome = "QUEUED_QUIET_HOURS"
        elif offline_mode:
            delivery_status = "PENDING_NETWORK"
            is_offline_queued = True
            queue_reason = "OFFLINE_MODE"
            sent_at = None
            delivered_at = None
            outcome = "QUEUED_OFFLINE"
        else:
            delivery_status = "DELIVERED"
            is_offline_queued = False
            queue_reason = None
            sent_at = now_utc
            delivered_at = now_utc
            outcome = "SENT_SUCCESSFULLY"

        message_log = MessageLog(
            id=msg_id,
            follow_up_id=follow_up.id,
            channel="WHATSAPP",
            idempotency_key=idempotency_key,
            template_code="FOLLOWUP_DUE_REMINDER",
            message_content=content,
            delivery_status=delivery_status,
            is_offline_queued=is_offline_queued,
            queue_reason=queue_reason,
            created_at=now_utc,
            sent_at=sent_at,
            delivered_at=delivered_at
        )
        db.add(message_log)

        # Update stage flags
        if rule_code == "DUE_TOMORROW":
            follow_up.reminder_t1_sent = True
        elif rule_code in ["DUE_TODAY", "DUE_DATE"]:
            follow_up.reminder_t0_sent = True

        if follow_up.status == "PENDING":
            follow_up.status = "REMINDER_SENT"

        follow_up.updated_at = now_utc

        try:
            db.commit()
            return message_log, outcome
        except IntegrityError:
            db.rollback()
            existing = db.query(MessageLog).filter(MessageLog.idempotency_key == idempotency_key).first()
            if existing:
                return existing, "ALREADY_SENT_IDEMPOTENT"
            raise

    @staticmethod
    def flush_outbox(db: Session, force: bool = False) -> Dict[str, Any]:
        """
        Releases queued simulator messages when the system permits dispatch.
        force may bypass quiet hours, but it never bypasses offline mode.
        """
        query = db.query(MessageLog).filter(
            MessageLog.is_offline_queued == True,
            MessageLog.delivery_status.in_(["QUEUED", "PENDING_NETWORK"])
        )
        queued_items = query.all()
        dispatched = 0
        skipped_quiet_hours = 0
        skipped_offline = 0

        now_utc = datetime.utcnow()
        for msg in queued_items:
            if settings.OFFLINE_MODE:
                skipped_offline += 1
                continue
            if not force:
                if msg.queue_reason == "QUIET_HOURS" and not is_within_send_window():
                    skipped_quiet_hours += 1
                    continue

            msg.delivery_status = "DELIVERED"
            msg.is_offline_queued = False
            msg.sent_at = now_utc
            msg.delivered_at = now_utc
            msg.queue_reason = None
            dispatched += 1

        db.commit()
        return {
            "scanned": len(queued_items),
            "dispatched": dispatched,
            "skipped_quiet_hours": skipped_quiet_hours,
            "skipped_offline": skipped_offline
        }

    @staticmethod
    def get_outbox(db: Session, limit: int = 50) -> List[MessageLog]:
        return db.query(MessageLog).filter(
            MessageLog.is_offline_queued == True
        ).order_by(MessageLog.created_at.desc()).limit(limit).all()
