import pytest
import concurrent.futures
from datetime import date, datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.user import User
from app.models.patient import Patient
from app.models.followup import FollowUp
from app.models.message import MessageLog
from app.models.response import PatientResponse
from app.models.callback import CallbackTask
from app.models.consent import CommunicationConsent
from app.models.audit import AuditLog
from app.schemas.patient import PatientCreate, PatientUpdate
from app.schemas.followup import FollowUpCreate, FollowUpUpdate
from app.schemas.callback import CallbackTaskUpdate
from app.services.patient_service import PatientService
from app.services.followup_service import FollowUpService
from app.services.scheduler_service import SchedulerService
from app.services.response_service import ResponseService
from app.services.callback_service import CallbackService
from app.services.dashboard_service import DashboardService
from app.services.notification_service import NotificationService
from app.services.optout_engine import OptOutEngine
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token

# Thread-safe in-memory SQLite engine with StaticPool
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

# 1. Phone Validation
def test_phone_validation(db):
    # Valid phone
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Valid Phone Patient",
        phone_number="+91-98765-43210",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    assert p.phone_number == "+919876543210"

    # Invalid phone (rejected)
    with pytest.raises(ValueError):
        PatientService.create_patient(db=db, patient_in=PatientCreate(
            full_name="Bad Phone Patient",
            phone_number="abcdefg",
            doctor_name="Dr. Roy",
            department="Cardiology"
        ))

# 2. Patient Edit
def test_patient_edit(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Original Name",
        phone_number="+91-98765-43210",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    updated = PatientService.update_patient(
        db=db,
        patient_id=p.id,
        patient_update=PatientUpdate(full_name="Corrected Name", phone_number="+91-98765-99999")
    )
    assert updated.full_name == "Corrected Name"
    assert updated.phone_number == "+919876599999"

# 3. Robust STOP variants (Testing all 7 auditor variants)
def test_all_stop_optout_variants(db):
    variants = [
        "STOP",
        "stop",
        "Stop.",
        "STOP please",
        "Please stop messaging me",
        "unsubscribe me",
        "बंद करो"
    ]
    for variant in variants:
        p = PatientService.create_patient(db=db, patient_in=PatientCreate(
            full_name=f"Patient {variant}",
            phone_number="+91-99999-11111",
            doctor_name="Dr. Roy",
            department="Cardiology",
            communication_consent=True
        ))
        flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
            patient_id=p.id,
            doctor_name="Dr. Roy",
            department="Cardiology",
            prescribed_followup_date=date.today()
        ))
        NotificationService.send_followup_reminder(db=db, follow_up=flw)

        res = ResponseService.process_patient_reply(db=db, follow_up_id=flw.id, raw_text=variant)
        assert res["response_type"] == "STOP_OPT_OUT", f"Failed for variant: {variant}"

        consent = db.query(CommunicationConsent).filter(CommunicationConsent.patient_id == p.id).first()
        assert consent.consent_status == "REVOKED", f"Consent not revoked for variant: {variant}"

# 4. Confirmation on CANCELLED / COMPLETED is strictly rejected
def test_confirm_cancelled_followup_rejected(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Cancel Test",
        phone_number="+91-98765-11111",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    flw.status = "CANCELLED"
    db.commit()

    # Replying "1" to a cancelled follow-up must be rejected!
    with pytest.raises(ValueError, match="terminal state"):
        ResponseService.process_patient_reply(db=db, follow_up_id=flw.id, raw_text="1")

# 5. Reschedule Callback Workflow: Requires New Date & Spawns Linked Event
def test_reschedule_callback_workflow(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Reschedule Patient",
        phone_number="+91-98765-22222",
        doctor_name="Dr. Iyer",
        department="Orthopedics"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Iyer",
        department="Orthopedics",
        prescribed_followup_date=date.today()
    ))
    # Patient requests reschedule
    ResponseService.process_patient_reply(db=db, follow_up_id=flw.id, raw_text="3")

    task = db.query(CallbackTask).filter(CallbackTask.follow_up_id == flw.id).first()
    assert task is not None
    assert task.status == "OPEN"

    # Staff resolves with new date (+7 days)
    new_date = date.today() + timedelta(days=7)
    CallbackService.update_task(
        db=db,
        task_id=task.id,
        update_in=CallbackTaskUpdate(
            status="COMPLETED",
            assigned_staff="Nurse Sarah",
            staff_notes="Patient called, agreed on next Tuesday",
            resolution_outcome="Appointment rescheduled with doctor"
        ),
        new_prescribed_date=new_date
    )

    db.refresh(flw)
    assert flw.status == "RESCHEDULED"
    assert flw.rescheduled_to_id is not None

    new_flw = db.query(FollowUp).filter(FollowUp.id == flw.rescheduled_to_id).first()
    assert new_flw is not None
    assert new_flw.prescribed_followup_date == new_date
    assert new_flw.status == "PENDING"

# 6. T-1 Advance Reminder Does NOT Block T-0 Due-Day Reminder!
def test_t1_reminder_does_not_block_t0_due_day(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Advance Reminder Patient",
        phone_number="+91-98765-33333",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    # Prescribed date is TOMORROW (T+1 from target date)
    tomorrow = date.today() + timedelta(days=1)
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=tomorrow
    ))

    # Day 1: Scheduler runs for today -> sends advance reminder (T-1)
    run_t1 = SchedulerService.run_scheduler(db=db, target_date=date.today())
    assert run_t1.reminders_sent == 1
    db.refresh(flw)
    assert flw.reminder_t1_sent is True
    assert flw.reminder_t0_sent is False

    # Day 2: Next day arrives! Target date is now the actual due date (tomorrow)
    run_t0 = SchedulerService.run_scheduler(db=db, target_date=tomorrow)
    assert run_t0.reminders_sent == 1  # Successfully sent T-0 reminder! Not blocked!
    db.refresh(flw)
    assert flw.reminder_t0_sent is True

# 7. Concurrency Safety: 8 simultaneous sends without IntegrityError crashes
def test_concurrent_sends_resilience(db):
    patients = []
    followups = []
    for i in range(8):
        p = PatientService.create_patient(db=db, patient_in=PatientCreate(
            full_name=f"Concurrent Patient {i}",
            phone_number=f"+91-98000-{i:05d}",
            doctor_name="Dr. Roy",
            department="Cardiology"
        ))
        flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
            patient_id=p.id,
            doctor_name="Dr. Roy",
            department="Cardiology",
            prescribed_followup_date=date.today()
        ))
        patients.append(p)
        followups.append(flw)

    def send_task(flw_id):
        session = TestingSession()
        try:
            flw_obj = session.query(FollowUp).filter(FollowUp.id == flw_id).first()
            msg, reason = NotificationService.send_followup_reminder(
                db=session,
                follow_up=flw_obj,
                rule_code="CONCURRENT_TEST"
            )
            return reason
        finally:
            session.close()

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(send_task, flw.id) for flw in followups]
        results = [f.result() for f in futures]

    # Every single one of the 8 distinct sends succeeded without unhandled crash!
    assert all(r == "SENT_SUCCESSFULLY" for r in results)

# 8. Authentication & Password Security
def test_auth_security():
    pwd = "HospitalPassword@2026"
    hashed = hash_password(pwd)
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    token = create_access_token({"sub": "USER-123", "role": "ADMIN"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "USER-123"
    assert payload["role"] == "ADMIN"

# 9. Audit Logging Verification
def test_audit_logging(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Audit Patient",
        phone_number="+91-98765-88888",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ), user_id="USER-1", user_email="admin@hospital.com")

    logs = db.query(AuditLog).filter(AuditLog.entity_id == p.id).all()
    assert len(logs) >= 1
    assert logs[0].action == "PATIENT_REGISTERED"
    assert logs[0].user_email == "admin@hospital.com"

# 10. Dashboard Metrics Cap & Distinct Responders (No 450% response rate)
def test_dashboard_distinct_response_rate(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Repeat Patient",
        phone_number="+91-98765-77777",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    NotificationService.send_followup_reminder(db=db, follow_up=flw)

    # Patient sends 5 repeat responses
    for i in range(5):
        ResponseService.process_patient_reply(db=db, follow_up_id=flw.id, raw_text="1")

    metrics = DashboardService.get_dashboard_metrics(db=db)
    # Even with 5 responses from 1 patient for 1 reminder, rate must be capped at 100.0%, NOT 500%!
    assert metrics.business.patient_response_rate_percent <= 100.0
    assert metrics.business.patient_response_rate_percent == 100.0
