# FollowCare — Project Progress & Implementation Status

## Hospital Deployment: Alokik Hospital Edition
- **Product Name**: FollowCare
- **Target Deployment**: Alokik Hospital (Windows Desktop / Hospital Local Server)
- **Deployment Mode**: Offline-First Single-Port Deployment (`http://localhost:8000`)
- **Configured Timezone**: `Asia/Kolkata` (IST)
- **Send Window / Quiet Hours**: Active 09:00 AM – 07:00 PM IST (Quiet hours: 19:00 – 09:00 IST)

---

## 1. Milestone Status Overview

| Milestone | Scope | Status | Verification |
|:---|:---|:---:|:---|
| **P0 Core Hardening** | Relational DB Schema, JWT Auth, Opt-out engine (7 STOP variants), State machine resilience, Concurrency safety | **COMPLETED** | 19 Automated Tests Passing |
| **P1 Pilot Readiness** | Timezone (IST), Quiet hours enforcement, Outbox/offline queue engine, Reception check-in & no-show, Database backup/restore, Windows offline packaging | **COMPLETED** | 34 Automated Tests Passing |

## Handover Update — 2026-11-29
- Anchored database and backup storage at the project root so launchers do not create separate databases. The existing `backend/followcare.db` was checked, found empty, and preserved.
- Added a Windows one-time installer that installs dependencies, builds the offline UI, and creates a desktop shortcut.
- Downloaded Alokik Hospital's logo into `frontend/public` and removed the external Google Fonts dependency.
- Added password changes, random first-run credentials for new databases, admin-only maintenance, and persisted scheduler pause/timing settings.
- Changed backup/restore to SQLite's online backup API, verify SHA-256 on restore, and add record counts to metadata.
- Added an additive startup migration for missing attendance/outbox columns in older SQLite files. Reproduced the scheduling failure on a temporary copy, verified scheduling succeeds after migration, then migrated the live DB after a fresh backup.
- Rotated the supplied database's legacy sample passwords after creating a pre-change safety backup. A second backup captures the current credentials and patient data.
- Final verification: 34 backend tests passed; the TypeScript production build passed; live localhost health, SPA, logo, admin/staff login, patient-list, and follow-up-read checks passed. Follow-up creation returned 201 on a temporary copy of the affected patient's DB.
- SMS/WhatsApp delivery remains simulated. Do not treat queued or simulated messages as patient notifications.

---

## 2. P1 Architecture & Feature Summary

### A. Hospital Timezone & Quiet Hours (`app/core/timezone.py`)
- Calendar evaluation strictly adheres to `Asia/Kolkata` (IST) wall clock time (`get_hospital_today()`, `get_hospital_now()`).
- Automated reminder jobs evaluate against the hospital's active outbound window (`09:00` to `19:00` IST).
- Off-hours jobs (e.g. at night) are held in the Outbox with `delivery_status="QUEUED"` and `queue_reason="QUIET_HOURS"`.

### B. Outbox & Offline Queue Engine (`app/services/notification_service.py`)
- Separates notification intent from simulated or live carrier transmission.
- Supports `OFFLINE_MODE=true` for offline hospital deployments: outbound messages enter `PENDING_NETWORK` state instead of falsely claiming delivery.
- Provides atomic outbox queue flushing (`POST /api/v1/simulator/outbox/flush`) when network is restored or staff triggers a sync.

### C. Reception Desk Physical Check-In (`app/services/followup_service.py`)
- Independent from patient confirmation:
  - **Patient Confirmation**: Patient indicates *intent* to visit via WhatsApp (`status="CONFIRMED"`).
  - **Reception Check-In**: Hospital receptionist verifies patient *physically arrived* at hospital desk (`status="CHECKED_IN"`, `attendance_status="ATTENDED"`).
  - **No-Show Tracking**: Patients who do not arrive are recorded (`status="NO_SHOW"`, `attendance_status="NO_SHOW"`).

### D. Disaster Recovery & Database Backups (`app/core/backup.py`)
- Executes SQLite `PRAGMA wal_checkpoint(TRUNCATE)` to flush all write-ahead log pages to disk.
- Runs `PRAGMA integrity_check` before copying.
- Generates SHA-256 checksums and accompanying JSON metadata files.
- Safe restore capability automatically takes a pre-restore safety snapshot before overwriting the active database.

### E. Single-Port Offline Packaging (`app/main.py` + `run_hospital.bat`)
- Built React frontend static bundle (`frontend/dist`) is directly served by FastAPI on port `8000`.
- Receptionists and hospital administrators open a single URL: `http://localhost:8000`.
- One-click launch script (`run_hospital.bat`) and Windows boot autostart installer (`setup_windows_autostart.bat`).

---

## 3. Verified End-to-End Workflows

1. **Patient Registration & Consent Capture**:
   - Patient registered with phone validation (`+919876543210`), assigned doctor and department.
   - Initial communication consent recorded with audit trail.
2. **Automated Follow-up Scheduling**:
   - Doctor prescribes follow-up date (T+7, T+15, T+30).
   - T-1 advance reminder and T-0 due-date reminder stages evaluated independently.
3. **Multilingual Opt-Out Engine**:
   - Inbound replies matching English ("STOP", "Please stop messaging me", "unsubscribe me") or Hindi ("बंद करो") immediately revoke consent and log audit events.
4. **Reschedule & Callback Escalation**:
   - Patient requesting a callback or reschedule creates an open triage ticket.
   - Staff rescheduling requires a valid future date, transitioning the previous follow-up to `RESCHEDULED` and linking to the newly spawned follow-up.
5. **Physical Reception Desk Check-in**:
   - Reception staff clicks "Check-In" on today's queue; records verified attendance and timestamp.
