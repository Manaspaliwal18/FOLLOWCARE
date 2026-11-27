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
