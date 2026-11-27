import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.response import PatientResponse
from app.models.followup import FollowUp
from app.models.consent import CommunicationConsent
from app.services.optout_engine import OptOutEngine
from app.services.callback_service import CallbackService
from app.services.audit_service import AuditService

def generate_response_id() -> str:
    year = datetime.utcnow().year
    return f"RES-{year}-{uuid.uuid4().hex[:6].upper()}"

class ResponseService:
    @staticmethod
    def process_patient_reply(
        db: Session,
        follow_up_id: str,
        raw_text: str,
        message_log_id: Optional[str] = None
    ) -> Dict[str, Any]:
        follow_up = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
        if not follow_up:
            raise ValueError(f"Follow-up with ID '{follow_up_id}' not found.")

        # Guard: Inactive / Terminal states reject confirmation replies
        if follow_up.status in ["CANCELLED", "COMPLETED"]:
            raise ValueError(
                f"Cannot process reply for follow-up {follow_up_id}: Event is already in terminal state '{follow_up.status}'."
            )

        cleaned = raw_text.strip().lower()
        response_type = "UNCLEAR"

        # Step 1: Robust STOP / Opt-Out Detection
        if OptOutEngine.is_opt_out(raw_text):
            response_type = "STOP_OPT_OUT"
        elif cleaned in ["1", "i will visit", "confirm", "yes", "i'll come", "will visit"]:
            response_type = "VISIT_CONFIRMED"
        elif cleaned in ["2", "please call me", "call me", "call", "callback"]:
            response_type = "CALLBACK_REQUESTED"
        elif cleaned in ["3", "i need to reschedule", "reschedule", "change date"]:
            response_type = "RESCHEDULE_REQUESTED"
        elif cleaned in ["4", "i have already visited", "already visited", "done", "visited"]:
            response_type = "ALREADY_VISITED"

        # Save Patient Response record with collision-free ID
        resp_id = generate_response_id()
        patient_response = PatientResponse(
            id=resp_id,
            follow_up_id=follow_up_id,
            message_log_id=message_log_id,
            response_type=response_type,
            raw_response_text=raw_text.strip(),
            received_at=datetime.utcnow()
        )
        db.add(patient_response)

        action_summary = ""

        # Step 2: Execute State Machine Transitions
        if response_type == "VISIT_CONFIRMED":
            follow_up.status = "CONFIRMED"
            follow_up.manual_call_avoided = True
            action_summary = "Follow-up confirmed by patient. Manual call avoided flag enabled."

        elif response_type == "CALLBACK_REQUESTED":
            follow_up.status = "CALLBACK_REQUESTED"
            task = CallbackService.create_task(
                db=db,
                follow_up_id=follow_up_id,
                reason="Patient requested phone callback via WhatsApp reminder"
            )
            action_summary = f"Callback task created ({task.id}). Assigned to staff review."

        elif response_type == "RESCHEDULE_REQUESTED":
            follow_up.status = "RESCHEDULE_REQUESTED"
            task = CallbackService.create_task(
                db=db,
                follow_up_id=follow_up_id,
                reason="Patient requested reschedule. Staff must confirm a new doctor appointment date."
            )
            action_summary = f"Reschedule task created ({task.id}). Staff action required."

        elif response_type == "ALREADY_VISITED":
            follow_up.status = "PENDING_STAFF_VERIFICATION"
            task = CallbackService.create_task(
                db=db,
                follow_up_id=follow_up_id,
                reason="Patient indicated they already visited. Staff verification required."
            )
            action_summary = "Marked for staff verification."

        elif response_type == "STOP_OPT_OUT":
            # Suppress future reminders immediately
            consent = db.query(CommunicationConsent).filter(
                CommunicationConsent.patient_id == follow_up.patient_id,
                CommunicationConsent.channel == "WHATSAPP"
            ).first()
            if consent:
                consent.consent_status = "REVOKED"
                consent.source = "PATIENT_INBOUND"
                consent.reason = f"Patient opted out via inbound message: '{raw_text[:80]}'"
                consent.consent_revoked_at = datetime.utcnow()
            
            follow_up.internal_notes = (
                (follow_up.internal_notes or "") + 
                f"\n[{datetime.utcnow().strftime('%Y-%m-%d %H:%M')}] Patient opted out (STOP received). Reminders suppressed."
            ).strip()

            AuditService.log_event(
                db=db,
                action="CONSENT_REVOKED_BY_PATIENT",
                entity_type="CONSENT",
                entity_id=f"{follow_up.patient_id}:WHATSAPP",
                details={"raw_text": raw_text, "follow_up_id": follow_up_id}
            )
            action_summary = "Patient opted out. All future automated communication suppressed."

        else:  # UNCLEAR
            task = CallbackService.create_task(
                db=db,
                follow_up_id=follow_up_id,
                reason=f"Unclear patient message received: '{raw_text[:100]}'. Manual follow-up needed."
            )
            action_summary = f"Flagged as unclear. Callback task created ({task.id})."

        follow_up.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(patient_response)

        return {
            "response_id": patient_response.id,
            "response_type": response_type,
            "follow_up_id": follow_up_id,
            "new_status": follow_up.status,
            "manual_call_avoided": follow_up.manual_call_avoided,
            "action_summary": action_summary
        }
