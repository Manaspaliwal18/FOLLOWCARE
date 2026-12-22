# FollowCare — Changelog

All notable changes to the FollowCare hospital follow-up automation platform are documented in this file.

## [Handover Hardening] - 2026-11-29

### Added and fixed
- Anchored SQLite data and backup paths to the project root to prevent split databases across launchers.
- Added Alokik Hospital's downloaded logo as a local asset and removed the external font dependency.
- Added a Windows one-time installer with dependency setup, production build, and desktop shortcut creation.
- Added password changes, random credentials on new databases, administrator-only maintenance, and persisted scheduler pause/timing controls.
- Made forced outbox flush respect offline mode; clarified that the WhatsApp UI is a simulator.
- Used SQLite online backup for snapshots and restore, verified backup checksums, and added record-count metadata.
- Updated the seed utility to preserve non-empty databases by default; `--force` now takes a safety backup first.
- Expanded the suite to 34 passing tests and smoke-checked the production bundle on localhost.
- Added startup migration for follow-up attendance and outbox columns missing from older SQLite databases; verified a follow-up could be created after migration without changing the live appointment list.

---

## [Phase P1: Pilot Readiness & Offline Installation] - 2026-11-28

### Added
- **Timezone Engine (`app/core/timezone.py`)**:
  - Implemented `get_hospital_timezone()`, `get_hospital_now()`, and `get_hospital_today()` pegged to `Asia/Kolkata` (IST).
  - Implemented `is_within_send_window()` restricting automatic reminders to 09:00 AM – 07:00 PM IST.
- **Outbox & Offline Queue Engine (`app/models/message.py`, `app/services/notification_service.py`)**:
  - Added outbox tracking columns: `is_offline_queued`, `queue_reason`, `retry_count`, `next_retry_at`, `delivered_at`.
  - Added quiet hours outbox queuing (`delivery_status="QUEUED"`, `queue_reason="QUIET_HOURS"`).
  - Added offline outbox queuing (`delivery_status="PENDING_NETWORK"`, `queue_reason="OFFLINE_MODE"`).
  - Implemented atomic `flush_outbox(db, force)` method to dispatch pending messages upon network resumption.
  - Added simulator endpoints: `GET /api/v1/simulator/outbox` and `POST /api/v1/simulator/outbox/flush`.
- **Reception Desk Physical Check-In & Attendance Tracking (`app/models/followup.py`, `app/services/followup_service.py`)**:
  - Added attendance fields: `attendance_status` (`PENDING`, `ATTENDED`, `NO_SHOW`), `checked_in_at`, `checked_in_by_user_id`.
  - Added `FollowUpService.check_in_patient()` and `FollowUpService.mark_no_show()`.
  - Added endpoints: `POST /api/v1/follow-ups/{id}/check-in` and `POST /api/v1/follow-ups/{id}/no-show`.
  - Added Check-In and No-Show action buttons to the Follow-up Queue UI (`FollowUpList.tsx`).
- **Database Backup & Disaster Recovery (`app/core/backup.py`, `app/api/v1/endpoints/system.py`)**:
  - Implemented `BackupManager.create_backup()` with SQLite `PRAGMA wal_checkpoint(TRUNCATE)`, `PRAGMA integrity_check`, SHA-256 checksum generation, and JSON metadata.
  - Implemented `BackupManager.list_backups()` and `BackupManager.restore_backup()` with pre-restore safety backups.
  - Added endpoints: `POST /api/v1/system/backup`, `GET /api/v1/system/backups`, `POST /api/v1/system/restore`, `GET /api/v1/system/status`.
  - Added Database Backup & System Environment management panel to `SettingsView.tsx`.
- **Offline Single-Port Packaging (`app/main.py`, `run_hospital.bat`, `setup_windows_autostart.bat`)**:
  - Configured FastAPI to mount and serve React static distribution (`frontend/dist`) on port `8000` with HTML5 SPA routing fallback.
  - Created Windows launch script `run_hospital.bat` and autostart registration script `setup_windows_autostart.bat`.
- **Test Suite Expansion**:
  - Added 9 new unit and integration tests covering quiet hours queuing, offline queuing, outbox flush, reception check-in, no-show recording, backup creation/checksum/restore, and SPA static delivery.
  - Total test count increased from 19 to 28 passing tests.

---

## [Phase P0: Core Hardening] - 2026-11-28

### Added
- **Authentication & RBAC (`app/core/security.py`, `app/models/user.py`)**:
  - User model with roles: `ADMIN`, `STAFF`.
  - JWT token generation and bcrypt password hashing.
  - Seeded default users (`admin@hospital.com`, `staff@hospital.com`).
  - Added `LoginView.tsx` and protected frontend route flow.
- **Audit Logging System (`app/models/audit.py`, `app/services/audit_service.py`)**:
  - Append-only `AuditLog` table capturing patient registrations, consent changes, follow-up edits, and reminder dispatches.
- **Multilingual Opt-Out Engine (`app/services/optout_engine.py`)**:
  - Regex and keyword matcher supporting 7 English and Hindi stop variants.
  - Automatic revocation of patient consent upon detection.
- **Collision-Free IDs & State Machine Hardening**:
  - UUID-based IDs (`PAT-YYYY-XXXXXX`, `FLW-YYYY-XXXXXX`, `MSG-YYYY-XXXXXX`, `CBT-YYYY-XXXXXX`).
  - Strict `VALID_FOLLOWUP_STATUSES` state machine.
  - Stage tracking flags (`reminder_t1_sent`, `reminder_t0_sent`) ensuring advance reminders do not block due-day reminders.
  - Dedicated reschedule workflow spawning linked follow-up records.
- **Dashboard Response Rate Normalization**:
  - Distinct responder calculation capped at 100.0%.
