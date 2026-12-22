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

# 11. Quiet Hours Outbox Queuing
def test_quiet_hours_queuing(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Quiet Hours Patient",
        phone_number="+91-98765-12345",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    # Explicitly enforce quiet hours (mocking overnight / off-hours dispatch)
    from unittest.mock import patch
    with patch("app.services.notification_service.is_within_send_window", return_value=False):
        msg, reason = NotificationService.send_followup_reminder(
            db=db,
            follow_up=flw,
            enforce_quiet_hours=True
        )
        assert reason == "QUEUED_QUIET_HOURS"
        assert msg is not None
        assert msg.delivery_status == "QUEUED"
        assert msg.is_offline_queued is True
        assert msg.queue_reason == "QUIET_HOURS"
        assert msg.sent_at is None
        assert msg.delivered_at is None

# 12. Offline Mode Outbox Queuing
def test_offline_mode_queuing(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Offline Mode Patient",
        phone_number="+91-98765-54321",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    msg, reason = NotificationService.send_followup_reminder(
        db=db,
        follow_up=flw,
        offline_mode=True
    )
    assert reason == "QUEUED_OFFLINE"
    assert msg is not None
    assert msg.delivery_status == "PENDING_NETWORK"
    assert msg.is_offline_queued is True
    assert msg.queue_reason == "OFFLINE_MODE"
    assert msg.sent_at is None

# 13. Outbox Flush Mechanism
def test_outbox_flush_mechanism(db, monkeypatch):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Flush Patient",
        phone_number="+91-98765-99887",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    msg, _ = NotificationService.send_followup_reminder(
        db=db,
        follow_up=flw,
        offline_mode=True
    )
    assert msg.delivery_status == "PENDING_NETWORK"

    # Simulate a network restoration. The offline flag must be cleared before
    # even a forced simulator flush can mark a message delivered.
    monkeypatch.setattr("app.services.notification_service.settings.OFFLINE_MODE", False)
    flush_res = NotificationService.flush_outbox(db=db, force=True)
    assert flush_res["dispatched"] >= 1

    db.refresh(msg)
    assert msg.delivery_status == "DELIVERED"
    assert msg.is_offline_queued is False
    assert msg.sent_at is not None
    assert msg.delivered_at is not None

def test_forced_outbox_flush_does_not_bypass_offline_mode(db, monkeypatch):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="Still Offline Patient",
        phone_number="+91-98765-99111",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    msg, _ = NotificationService.send_followup_reminder(db=db, follow_up=flw, offline_mode=True)
    monkeypatch.setattr("app.services.notification_service.settings.OFFLINE_MODE", True)

    result = NotificationService.flush_outbox(db=db, force=True)

    assert result["dispatched"] == 0
    assert result["skipped_offline"] == 1
    db.refresh(msg)
    assert msg.delivery_status == "PENDING_NETWORK"
    assert msg.sent_at is None

# 14. Physical Check-In at Reception Desk
def test_patient_check_in(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="CheckIn Patient",
        phone_number="+91-98765-66778",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    assert flw.attendance_status == "PENDING"

    checked_in = FollowUpService.check_in_patient(
        db=db,
        followup_id=flw.id,
        user_id="USER-REC-1",
        user_email="reception@hospital.com"
    )
    assert checked_in.status == "CHECKED_IN"
    assert checked_in.attendance_status == "ATTENDED"
    assert checked_in.checked_in_at is not None
    assert checked_in.checked_in_by_user_id == "USER-REC-1"
    assert checked_in.manual_call_avoided is True

# 15. Mark Patient No-Show
def test_patient_no_show(db):
    p = PatientService.create_patient(db=db, patient_in=PatientCreate(
        full_name="NoShow Patient",
        phone_number="+91-98765-11223",
        doctor_name="Dr. Roy",
        department="Cardiology"
    ))
    flw = FollowUpService.create_followup(db=db, followup_in=FollowUpCreate(
        patient_id=p.id,
        doctor_name="Dr. Roy",
        department="Cardiology",
        prescribed_followup_date=date.today()
    ))
    no_show = FollowUpService.mark_no_show(
        db=db,
        followup_id=flw.id,
        reason="Did not arrive by 5 PM"
    )
    assert no_show.status == "NO_SHOW"
    assert no_show.attendance_status == "NO_SHOW"
    assert "Did not arrive by 5 PM" in (no_show.internal_notes or "")

# 16. Database Backup, Checksum Verification and Safe Restore
def test_database_backup_and_restore(tmp_path):
    import sqlite3
    from app.core.backup import BackupManager, compute_sha256, verify_sqlite_integrity

    # Create dummy live SQLite database in tmp_path
    db_file = tmp_path / "test_followcare.db"
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE test_table (id INTEGER PRIMARY KEY, name TEXT);")
    conn.execute("INSERT INTO test_table (name) VALUES ('Alokik Patient 1');")
    conn.commit()
    conn.close()

    backup_dir = tmp_path / "backups"

    from unittest.mock import patch
    with patch("app.core.backup.get_db_file_path", return_value=str(db_file)):
        meta = BackupManager.create_backup(backup_dir=str(backup_dir))
        assert meta["filename"].startswith("followcare_backup_")
        assert meta["integrity"] == "OK"
        assert meta["sha256"] is not None

        # List backups
        backups = BackupManager.list_backups(backup_dir=str(backup_dir))
        assert len(backups) == 1
        assert backups[0]["filename"] == meta["filename"]

        # Modify live db
        conn2 = sqlite3.connect(str(db_file))
        conn2.execute("INSERT INTO test_table (name) VALUES ('Corrupted Data');")
        conn2.commit()
        conn2.close()

        # Restore from backup
        res = BackupManager.restore_backup(backup_filename=meta["filename"], backup_dir=str(backup_dir))
        assert res["status"] == "RESTORED"

        # Verify restored DB only contains original record
        conn3 = sqlite3.connect(str(db_file))
        rows = conn3.execute("SELECT name FROM test_table;").fetchall()
        conn3.close()
        assert len(rows) == 1
        assert rows[0][0] == "Alokik Patient 1"
