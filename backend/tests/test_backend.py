import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.models.user import User
from app.core.security import hash_password, create_access_token
from app.main import app

# StaticPool ensures in-memory SQLite is shared across all connections and TestClient requests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

AUTH_HEADERS = {}

@pytest.fixture(autouse=True)
def setup_test_db_and_auth():
    global AUTH_HEADERS
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # Seed Admin User for Authentication
    db = TestingSessionLocal()
    admin_user = User(
        id="ADMIN-TEST-ID-1234",
        email="admin@hospital.com",
        hashed_password=hash_password("Admin@123"),
        full_name="Admin Tester",
        role="ADMIN",
        is_active=True
    )
    db.add(admin_user)
    db.commit()
    db.close()

    token = create_access_token({"sub": "ADMIN-TEST-ID-1234", "email": "admin@hospital.com", "role": "ADMIN"})
    AUTH_HEADERS = {"Authorization": f"Bearer {token}"}
    yield

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_spa_frontend_served_from_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "FollowCare" in response.text or "vite" in response.text.lower() or "root" in response.text

def test_unauthenticated_request_rejected():
    # Without Auth headers, endpoints must reject with 401 Unauthorized
    response = client.get("/api/v1/patients")
    assert response.status_code == 401

def test_patient_registration_and_consent():
    payload = {
        "full_name": "Test Patient",
        "phone_number": "+91-99999-88888",
        "doctor_name": "Dr. Smith",
        "department": "Cardiology",
        "hospital_branch": "North Wing",
        "communication_consent": True
    }
    response = client.post("/api/v1/patients", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 201
    data = response.json()
    assert data["id"].startswith("PAT-")
    assert data["full_name"] == "Test Patient"
    assert len(data["consents"]) == 1
    assert data["consents"][0]["consent_status"] == "GRANTED"

def test_multiple_followups_for_one_patient():
    p_res = client.post("/api/v1/patients", json={
        "full_name": "Multi Visit Patient",
        "phone_number": "+91-98765-43210",
        "doctor_name": "Dr. Adams",
        "department": "General Medicine",
        "communication_consent": True
    }, headers=AUTH_HEADERS)
    assert p_res.status_code == 201
    patient_id = p_res.json()["id"]

    flw1_res = client.post("/api/v1/follow-ups", json={
        "patient_id": patient_id,
        "doctor_name": "Dr. Adams",
        "department": "General Medicine",
        "prescribed_followup_date": (date.today() + timedelta(days=7)).isoformat()
    }, headers=AUTH_HEADERS)
    assert flw1_res.status_code == 201

    flw2_res = client.post("/api/v1/follow-ups", json={
        "patient_id": patient_id,
        "doctor_name": "Dr. Baker",
        "department": "Cardiology",
        "prescribed_followup_date": (date.today() + timedelta(days=30)).isoformat()
    }, headers=AUTH_HEADERS)
    assert flw2_res.status_code == 201

    detail_res = client.get(f"/api/v1/patients/{patient_id}", headers=AUTH_HEADERS)
    assert detail_res.status_code == 200
    assert detail_res.json()["follow_up_count"] == 2

def test_scheduler_idempotency_and_no_duplicates():
    p_res = client.post("/api/v1/patients", json={
        "full_name": "Due Today Patient",
        "phone_number": "+91-98888-11111",
        "doctor_name": "Dr. Ananya Roy",
        "department": "Cardiology",
        "communication_consent": True
    }, headers=AUTH_HEADERS)
    patient_id = p_res.json()["id"]

    today_str = date.today().isoformat()
    client.post("/api/v1/follow-ups", json={
        "patient_id": patient_id,
        "doctor_name": "Dr. Ananya Roy",
        "department": "Cardiology",
        "prescribed_followup_date": today_str
    }, headers=AUTH_HEADERS)

    run1 = client.post("/api/v1/scheduler/run-now", headers=AUTH_HEADERS)
    assert run1.status_code == 200
    res1 = run1.json()
    assert res1["reminders_sent"] == 1
    assert res1["skipped_already_sent"] == 0

    run2 = client.post("/api/v1/scheduler/run-now", headers=AUTH_HEADERS)
    assert run2.status_code == 200
    res2 = run2.json()
    assert res2["reminders_sent"] == 0
    assert res2["scanned_followups"] == 0 or res2["skipped_already_sent"] == 1

def test_opt_out_suppression():
    p_res = client.post("/api/v1/patients", json={
        "full_name": "Opted Out Patient",
        "phone_number": "+91-98888-22222",
        "doctor_name": "Dr. Kapoor",
        "department": "Orthopedics",
        "communication_consent": False
    }, headers=AUTH_HEADERS)
    patient_id = p_res.json()["id"]

    client.post("/api/v1/follow-ups", json={
        "patient_id": patient_id,
        "doctor_name": "Dr. Kapoor",
        "department": "Orthopedics",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS)

    run = client.post("/api/v1/scheduler/run-now", headers=AUTH_HEADERS)
    assert run.status_code == 200
    res = run.json()
    assert res["reminders_sent"] == 0
    assert res["skipped_opt_out"] == 1

def test_patient_confirmation_and_call_avoided():
    p = client.post("/api/v1/patients", json={
        "full_name": "Confirming Patient",
        "phone_number": "+91-98888-33333",
        "doctor_name": "Dr. Roy",
        "department": "Cardiology",
        "communication_consent": True
    }, headers=AUTH_HEADERS).json()

    flw = client.post("/api/v1/follow-ups", json={
        "patient_id": p["id"],
        "doctor_name": "Dr. Roy",
        "department": "Cardiology",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS).json()

    client.post("/api/v1/scheduler/run-now", headers=AUTH_HEADERS)

    resp = client.post("/api/v1/simulator/patient-response", json={
        "follow_up_id": flw["id"],
        "action_text": "1"
    }, headers=AUTH_HEADERS)
    assert resp.status_code == 200
    r_data = resp.json()
    assert r_data["response_type"] == "VISIT_CONFIRMED"
    assert r_data["new_status"] == "CONFIRMED"
    assert r_data["manual_call_avoided"] is True

    metrics = client.get("/api/v1/dashboard/metrics", headers=AUTH_HEADERS).json()
    assert metrics["business"]["manual_calls_avoided"] == 1
    assert metrics["business"]["estimated_staff_time_saved_minutes"] == 5.0

def test_callback_creation_and_resolution():
    p = client.post("/api/v1/patients", json={
        "full_name": "Callback Patient",
        "phone_number": "+91-98888-44444",
        "doctor_name": "Dr. Iyer",
        "department": "Orthopedics",
        "communication_consent": True
    }, headers=AUTH_HEADERS).json()

    flw = client.post("/api/v1/follow-ups", json={
        "patient_id": p["id"],
        "doctor_name": "Dr. Iyer",
        "department": "Orthopedics",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS).json()

    client.post("/api/v1/simulator/patient-response", json={
        "follow_up_id": flw["id"],
        "action_text": "Please call me"
    }, headers=AUTH_HEADERS)

    callbacks = client.get("/api/v1/callbacks?status=OPEN", headers=AUTH_HEADERS).json()
    assert len(callbacks) == 1
    cb_id = callbacks[0]["id"]

    resolve_res = client.patch(f"/api/v1/callbacks/{cb_id}", json={
        "status": "COMPLETED",
        "assigned_staff": "Nurse Sarah",
        "staff_notes": "Called patient.",
        "resolution_outcome": "Patient already consulted doctor"
    }, headers=AUTH_HEADERS)
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "COMPLETED"

def test_stop_unsubscribes_patient():
    p = client.post("/api/v1/patients", json={
        "full_name": "Unsubscribe Patient",
        "phone_number": "+91-98888-55555",
        "doctor_name": "Dr. Patel",
        "department": "Pediatrics",
        "communication_consent": True
    }, headers=AUTH_HEADERS).json()

    flw = client.post("/api/v1/follow-ups", json={
        "patient_id": p["id"],
        "doctor_name": "Dr. Patel",
        "department": "Pediatrics",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS).json()

    resp = client.post("/api/v1/simulator/patient-response", json={
        "follow_up_id": flw["id"],
        "action_text": "STOP"
    }, headers=AUTH_HEADERS)
    assert resp.status_code == 200
    assert resp.json()["response_type"] == "STOP_OPT_OUT"

    patient_detail = client.get(f"/api/v1/patients/{p['id']}", headers=AUTH_HEADERS).json()
    assert patient_detail["consents"][0]["consent_status"] == "REVOKED"

def test_check_in_and_no_show_endpoints():
    p = client.post("/api/v1/patients", json={
        "full_name": "Reception CheckIn Patient",
        "phone_number": "+91-98888-66666",
        "doctor_name": "Dr. Patel",
        "department": "Pediatrics",
        "communication_consent": True
    }, headers=AUTH_HEADERS).json()

    flw = client.post("/api/v1/follow-ups", json={
        "patient_id": p["id"],
        "doctor_name": "Dr. Patel",
        "department": "Pediatrics",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS).json()

    # Test physical check-in
    checkin_res = client.post(f"/api/v1/follow-ups/{flw['id']}/check-in", headers=AUTH_HEADERS)
    assert checkin_res.status_code == 200
    c_data = checkin_res.json()
    assert c_data["status"] == "CHECKED_IN"
    assert c_data["attendance_status"] == "ATTENDED"
    assert c_data["checked_in_at"] is not None

    # Create a 2nd follow-up to test no-show
    flw2 = client.post("/api/v1/follow-ups", json={
        "patient_id": p["id"],
        "doctor_name": "Dr. Patel",
        "department": "Pediatrics",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS).json()

    noshow_res = client.post(f"/api/v1/follow-ups/{flw2['id']}/no-show", json={"reason": "Unreachable"}, headers=AUTH_HEADERS)
    assert noshow_res.status_code == 200
    n_data = noshow_res.json()
    assert n_data["status"] == "NO_SHOW"
    assert n_data["attendance_status"] == "NO_SHOW"

def test_system_status_and_outbox_endpoints():
    status_res = client.get("/api/v1/system/status", headers=AUTH_HEADERS)
    assert status_res.status_code == 200
    s_data = status_res.json()
    assert s_data["hospital_name"] == "Alokik Hospital"
    assert s_data["hospital_timezone"] == "Asia/Kolkata"

    outbox_res = client.get("/api/v1/simulator/outbox", headers=AUTH_HEADERS)
    assert outbox_res.status_code == 200
    assert isinstance(outbox_res.json(), list)

    flush_res = client.post("/api/v1/simulator/outbox/flush?force=true", headers=AUTH_HEADERS)
    assert flush_res.status_code == 200
    assert "dispatched" in flush_res.json()

def test_password_change_requires_current_password_and_new_password_works():
    changed = client.post("/api/v1/auth/change-password", json={
        "current_password": "Admin@123",
        "new_password": "Alokik-Hospital-Admin-2026!"
    }, headers=AUTH_HEADERS)
    assert changed.status_code == 204

    old_login = client.post("/api/v1/auth/login", json={
        "email": "admin@hospital.com", "password": "Admin@123"
    })
    new_login = client.post("/api/v1/auth/login", json={
        "email": "admin@hospital.com", "password": "Alokik-Hospital-Admin-2026!"
    })
    assert old_login.status_code == 401
    assert new_login.status_code == 200

def test_scheduler_settings_persist_and_disable_automatic_runs():
    patient = client.post("/api/v1/patients", json={
        "full_name": "Settings Test Patient",
        "phone_number": "+91-98888-77777",
        "doctor_name": "Dr. Roy",
        "department": "Cardiology",
        "communication_consent": True
    }, headers=AUTH_HEADERS).json()
    client.post("/api/v1/follow-ups", json={
        "patient_id": patient["id"],
        "doctor_name": "Dr. Roy",
        "department": "Cardiology",
        "prescribed_followup_date": date.today().isoformat()
    }, headers=AUTH_HEADERS)

    saved = client.put("/api/v1/scheduler/config", json={
        "remind_on_due_date": False,
        "remind_one_day_before": False,
        "interval_hours": 24,
        "active": False,
        "avg_call_minutes": 7.5
    }, headers=AUTH_HEADERS)
    assert saved.status_code == 200
    assert client.get("/api/v1/scheduler/config", headers=AUTH_HEADERS).json()["avg_call_minutes"] == 7.5
    run = client.post("/api/v1/scheduler/run-now", headers=AUTH_HEADERS)
    assert run.status_code == 200
    assert run.json()["reminders_sent"] == 0
    assert run.json()["scanned_followups"] == 0

def test_staff_cannot_create_backups_or_change_system_settings():
    db = TestingSessionLocal()
    staff = User(
        id="STAFF-TEST-ID-1234",
        email="staff@hospital.com",
        hashed_password=hash_password("Long-Staff-Password-2026!"),
        full_name="Staff Tester",
        role="STAFF",
        is_active=True,
    )
    staff_id = staff.id
    staff_email = staff.email
    staff_role = staff.role
    db.add(staff)
    db.commit()
    db.close()
    token = create_access_token({"sub": staff_id, "email": staff_email, "role": staff_role})
    headers = {"Authorization": f"Bearer {token}"}

    backup = client.post("/api/v1/system/backup", headers=headers)
    settings = client.put("/api/v1/scheduler/config", json={
        "remind_on_due_date": True,
        "remind_one_day_before": True,
        "interval_hours": 24,
        "active": True,
        "avg_call_minutes": 5
    }, headers=headers)
    assert backup.status_code == 403
    assert settings.status_code == 403

def test_admin_backup_restore_api_uses_verified_snapshot(tmp_path, monkeypatch):
    import sqlite3
    from app.core import backup as backup_module
    from app.core.config import settings as app_settings

    live_db = tmp_path / "live.db"
    backup_dir = tmp_path / "backups"
    connection = sqlite3.connect(live_db)
    connection.execute("CREATE TABLE restore_probe (value TEXT NOT NULL)")
    connection.execute("INSERT INTO restore_probe VALUES ('before')")
    connection.commit()
    connection.close()
    monkeypatch.setattr(backup_module, "get_db_file_path", lambda: str(live_db))
    monkeypatch.setattr(app_settings, "BACKUP_DIR", str(backup_dir))

    created = client.post("/api/v1/system/backup", headers=AUTH_HEADERS)
    assert created.status_code == 200
    filename = created.json()["filename"]
    connection = sqlite3.connect(live_db)
    connection.execute("UPDATE restore_probe SET value = 'after'")
    connection.commit()
    connection.close()

    restored = client.post("/api/v1/system/restore", json={"filename": filename}, headers=AUTH_HEADERS)
    assert restored.status_code == 200
    connection = sqlite3.connect(live_db)
    value = connection.execute("SELECT value FROM restore_probe").fetchone()[0]
    connection.close()
    assert value == "before"

def test_legacy_sqlite_schema_is_upgraded_without_losing_rows(tmp_path):
    import sqlite3
    from sqlalchemy import create_engine, inspect
    from app.db.migrations import upgrade_schema

    legacy_db = tmp_path / "legacy.db"
    connection = sqlite3.connect(legacy_db)
    connection.execute("CREATE TABLE follow_ups (id TEXT PRIMARY KEY, status TEXT NOT NULL)")
    connection.execute("INSERT INTO follow_ups VALUES ('FLW-OLD-1', 'PENDING')")
    connection.execute("CREATE TABLE message_logs (id TEXT PRIMARY KEY, sent_at DATETIME)")
    connection.execute("INSERT INTO message_logs VALUES ('MSG-OLD-1', '2026-11-28 10:00:00')")
    connection.commit()
    connection.close()

    migration_engine = create_engine(f"sqlite:///{legacy_db.as_posix()}")
    applied = upgrade_schema(migration_engine)
    inspector = inspect(migration_engine)
    followup_columns = {column["name"] for column in inspector.get_columns("follow_ups")}
    message_columns = {column["name"] for column in inspector.get_columns("message_logs")}
    with migration_engine.connect() as migrated:
        followup = migrated.exec_driver_sql("SELECT id, attendance_status FROM follow_ups").one()
        message = migrated.exec_driver_sql("SELECT id, created_at, is_offline_queued FROM message_logs").one()
    migration_engine.dispose()

    assert len(applied) == 9
    assert {"attendance_status", "checked_in_at", "checked_in_by_user_id"} <= followup_columns
    assert {"is_offline_queued", "queue_reason", "retry_count", "next_retry_at", "created_at", "delivered_at"} <= message_columns
    assert followup == ("FLW-OLD-1", "PENDING")
    assert message[0] == "MSG-OLD-1"
    assert message[1] == "2026-11-28 10:00:00"
    assert message[2] == 0
