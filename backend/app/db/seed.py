import logging
import uuid
import secrets
import argparse
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, Base, engine
from app.models.user import User
from app.models.patient import Patient
from app.models.consent import CommunicationConsent
from app.models.followup import FollowUp
from app.models.message import MessageLog
from app.models.response import PatientResponse
from app.models.callback import CallbackTask
from app.core.security import hash_password
from app.services.channels.whatsapp_simulator import WhatsAppSimulator
from app.core.backup import BackupManager
from app.core.timezone import get_hospital_today

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SeedData")

# Strictly synthetic patient data with dummy numbers (99999-XXXXX)
SYNTHETIC_PATIENTS = [
    {
        "name": "Synthetic Patient Alpha",
        "phone": "+91-99999-00001",
        "doctor": "Dr. Ananya Roy",
        "dept": "Cardiology",
        "offset": 0,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Beta",
        "phone": "+91-99999-00002",
        "doctor": "Dr. Rajesh Iyer",
        "dept": "Orthopedics",
        "offset": 0,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Gamma",
        "phone": "+91-99999-00003",
        "doctor": "Dr. Sunita Kapoor",
        "dept": "General Medicine",
        "offset": 0,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Delta",
        "phone": "+91-99999-00004",
        "doctor": "Dr. Arvind Patel",
        "dept": "Pediatrics",
        "offset": 0,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Epsilon",
        "phone": "+91-99999-00005",
        "doctor": "Dr. Ananya Roy",
        "dept": "Cardiology",
        "offset": 1,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Zeta",
        "phone": "+91-99999-00006",
        "doctor": "Dr. Deepak Verma",
        "dept": "Dermatology",
        "offset": 1,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Eta",
        "phone": "+91-99999-00007",
        "doctor": "Dr. Sunita Kapoor",
        "dept": "General Medicine",
        "offset": 0,
        "status": "REMINDER_SENT",
        "consent": "GRANTED",
        "send_msg": True
    },
    {
        "name": "Synthetic Patient Theta",
        "phone": "+91-99999-00008",
        "doctor": "Dr. Rajesh Iyer",
        "dept": "Orthopedics",
        "offset": 0,
        "status": "REMINDER_SENT",
        "consent": "GRANTED",
        "send_msg": True
    },
    {
        "name": "Synthetic Patient Iota",
        "phone": "+91-99999-00009",
        "doctor": "Dr. Ananya Roy",
        "dept": "Cardiology",
        "offset": -1,
        "status": "CONFIRMED",
        "manual_call_avoided": True,
        "consent": "GRANTED",
        "send_msg": True,
        "response": {"type": "VISIT_CONFIRMED", "text": "1"}
    },
    {
        "name": "Synthetic Patient Kappa",
        "phone": "+91-99999-00010",
        "doctor": "Dr. Arvind Patel",
        "dept": "Pediatrics",
        "offset": -1,
        "status": "CONFIRMED",
        "manual_call_avoided": True,
        "consent": "GRANTED",
        "send_msg": True,
        "response": {"type": "VISIT_CONFIRMED", "text": "I will visit"}
    },
    {
        "name": "Synthetic Patient Lambda",
        "phone": "+91-99999-00011",
        "doctor": "Dr. Rajesh Iyer",
        "dept": "Orthopedics",
        "offset": 0,
        "status": "CALLBACK_REQUESTED",
        "consent": "GRANTED",
        "send_msg": True,
        "response": {"type": "CALLBACK_REQUESTED", "text": "2"},
        "callback": {
            "reason": "Patient requested callback via WhatsApp",
            "status": "OPEN"
        }
    },
    {
        "name": "Synthetic Patient Mu",
        "phone": "+91-99999-00012",
        "doctor": "Dr. Ananya Roy",
        "dept": "Cardiology",
        "offset": 0,
        "status": "RESCHEDULE_REQUESTED",
        "consent": "GRANTED",
        "send_msg": True,
        "response": {"type": "RESCHEDULE_REQUESTED", "text": "3"},
        "callback": {
            "reason": "Patient requested reschedule of appointment date",
            "status": "OPEN"
        }
    },
    {
        "name": "Synthetic Patient Nu (Opted Out)",
        "phone": "+91-99999-00013",
        "doctor": "Dr. Rajesh Iyer",
        "dept": "Orthopedics",
        "offset": 0,
        "status": "PENDING",
        "consent": "REVOKED",
        "notes": "Patient opted out (STOP received). Reminders suppressed."
    },
    {
        "name": "Synthetic Patient Xi",
        "phone": "+91-99999-00014",
        "doctor": "Dr. Arvind Patel",
        "dept": "Pediatrics",
        "offset": 7,
        "status": "PENDING",
        "consent": "GRANTED"
    },
    {
        "name": "Synthetic Patient Omicron",
        "phone": "+91-99999-00015",
        "doctor": "Dr. Deepak Verma",
        "dept": "Dermatology",
        "offset": 14,
        "status": "PENDING",
        "consent": "GRANTED"
    }
]

def seed_database(db: Session, force: bool = False):
    logger.info("Initializing FollowCare database tables...")
    Base.metadata.create_all(bind=engine)

    if force:
        if db.query(Patient).count() > 0:
            BackupManager.create_backup()
        db.query(CallbackTask).delete()
        db.query(PatientResponse).delete()
        db.query(MessageLog).delete()
        db.query(FollowUp).delete()
        db.query(CommunicationConsent).delete()
        db.query(Patient).delete()
        db.query(User).delete()
        db.commit()
    elif db.query(Patient).count() > 0:
        logger.info("Patient records already exist; leaving the database unchanged.")
        return

    # Seed Default Users
    if db.query(User).count() == 0:
        admin_password = secrets.token_urlsafe(18)
        staff_password = secrets.token_urlsafe(18)
        admin = User(
            id=str(uuid.uuid4()),
            email="admin@hospital.com",
            hashed_password=hash_password(admin_password),
            full_name="Hospital Administrator",
            role="ADMIN",
            is_active=True
        )
        staff = User(
            id=str(uuid.uuid4()),
            email="staff@hospital.com",
            hashed_password=hash_password(staff_password),
            full_name="Care Coordinator Staff",
            role="STAFF",
            is_active=True
        )
        db.add(admin)
        db.add(staff)
        db.commit()
        logger.warning(
            "First-run credentials (change after login): admin@hospital.com / %s; staff@hospital.com / %s",
            admin_password,
            staff_password,
        )

    today = get_hospital_today()

    for idx, p_data in enumerate(SYNTHETIC_PATIENTS):
        p_id = f"PAT-2026-SYN{idx+1:03d}"
        
        patient = Patient(
            id=p_id,
            full_name=p_data["name"],
            phone_number=p_data["phone"],
            doctor_name=p_data["doctor"],
            department=p_data["dept"],
            hospital_branch="Main Care Center",
            visit_date=today - timedelta(days=14),
            created_at=datetime.utcnow() - timedelta(days=14),
            updated_at=datetime.utcnow() - timedelta(days=14)
        )
        db.add(patient)
        db.flush()

        consent = CommunicationConsent(
            patient_id=p_id,
            channel="WHATSAPP",
            consent_status=p_data["consent"],
            source="REGISTRATION",
            reason="Synthetic test dataset",
            consent_given_at=datetime.utcnow() - timedelta(days=14),
            consent_revoked_at=datetime.utcnow() if p_data["consent"] == "REVOKED" else None
        )
        db.add(consent)

        flw_id = f"FLW-2026-SYN{idx+1:03d}"
        prescribed_date = today + timedelta(days=p_data["offset"])

        followup = FollowUp(
            id=flw_id,
            patient_id=p_id,
            doctor_name=p_data["doctor"],
            department=p_data["dept"],
            visit_date=patient.visit_date,
            prescribed_followup_date=prescribed_date,
            status=p_data["status"],
            reminder_t1_sent=p_data.get("send_msg", False),
            reminder_t0_sent=p_data.get("send_msg", False) if p_data["offset"] == 0 else False,
            manual_call_avoided=p_data.get("manual_call_avoided", False),
            internal_notes=p_data.get("notes"),
            created_at=datetime.utcnow() - timedelta(days=7),
            updated_at=datetime.utcnow()
        )
        db.add(followup)
        db.flush()

        msg_id = None
        if p_data.get("send_msg"):
            msg_id = f"MSG-2026-SYN{idx+1:03d}"
            key = WhatsAppSimulator.generate_idempotency_key(flw_id, "DUE_DATE", prescribed_date)
            content = WhatsAppSimulator.render_reminder_template(
                patient_name=p_data["name"],
                doctor_name=p_data["doctor"],
                follow_up_date=prescribed_date
            )
            msg = MessageLog(
                id=msg_id,
                follow_up_id=flw_id,
                channel="WHATSAPP",
                idempotency_key=key,
                template_code="FOLLOWUP_DUE_REMINDER",
                message_content=content,
                delivery_status="DELIVERED",
                sent_at=datetime.utcnow() - timedelta(hours=2)
            )
            db.add(msg)
            db.flush()

        if p_data.get("response"):
            resp_info = p_data["response"]
            resp = PatientResponse(
                id=f"RES-2026-SYN{idx+1:03d}",
                follow_up_id=flw_id,
                message_log_id=msg_id,
                response_type=resp_info["type"],
                raw_response_text=resp_info["text"],
                received_at=datetime.utcnow() - timedelta(hours=1)
            )
            db.add(resp)

        if p_data.get("callback"):
            cb_info = p_data["callback"]
            task = CallbackTask(
                id=f"CLB-2026-SYN{idx+1:03d}",
                follow_up_id=flw_id,
                callback_reason=cb_info["reason"],
                status=cb_info["status"],
                created_at=datetime.utcnow() - timedelta(hours=1)
            )
            db.add(task)

    db.commit()
    logger.info("Successfully seeded database with strictly synthetic patient data.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed synthetic FollowCare sample records.")
    parser.add_argument("--force", action="store_true", help="Back up and replace existing records with synthetic demo data.")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        seed_database(db, force=args.force)
    finally:
        db.close()
