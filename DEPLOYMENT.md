# FollowCare — Offline Deployment Guide (Alokik Hospital)

This guide documents how to install, configure, operate, and maintain the **FollowCare** platform for a standalone, offline-first deployment at **Alokik Hospital**.

---

## 1. System Requirements

- **Operating System**: Windows 10 / Windows 11 / Windows Server 2019+
- **Python Runtime**: Python 3.11+ (with `pip`)
- **Node.js LTS + npm**: Needed only for the one-time installation/build
- **Web Browser**: Google Chrome, Microsoft Edge, or Mozilla Firefox
- **Network Access**: None required (completely offline-first; internet access optional for remote WhatsApp gateway sync)

---

## 2. Directory Structure

```
D:\FollowCare\
├── backend/
│   ├── app/                    # FastAPI application, models, services, endpoints
│   ├── tests/                  # Pytest automated test suite
│   └── requirements.txt
├── frontend/
│   ├── dist/                   # Production-built React SPA static bundle
│   ├── src/                    # React + TypeScript source code
│   └── package.json
├── backups/                    # SQLite database backups with SHA-256 metadata
├── followcare.db               # Embedded SQLite database (WAL mode)
├── run_hospital.bat            # One-click startup script
├── setup_windows_autostart.bat # Windows autostart shortcut creator
└── README.md
```

---

## 3. Initial One-Time Installation

Copy the project folder to `D:\FollowCare`, then double-click `install_hospital.bat` once. It installs the Python and Node packages, builds `frontend/dist`, and creates a desktop shortcut; Node and npm are not needed for daily use. Setup requires internet access to fetch packages. After installation, the application itself runs locally without internet.

### Optional: Configure Windows Autostart
To have FollowCare automatically launch whenever the hospital computer boots up:
- Double-click `setup_windows_autostart.bat`.
- This creates a shortcut in the Windows Startup directory (`shell:startup`).

---

## 4. Starting the Application

### Option A: Graphical Launcher
Double-click `run_hospital.bat`.
1. The script initializes environment variables (`HOSPITAL_NAME="Alokik Hospital"`, `HOSPITAL_TIMEZONE="Asia/Kolkata"`).
2. It launches the unified service on port `8000`, bound to this computer only.
3. It automatically opens `http://localhost:8000` in the default web browser.

### Option B: Command Line Launcher
```cmd
set PYTHONPATH=%CD%\backend;%PYTHONPATH%
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

---

## 5. User Accounts and Access

The first launch of a new database creates administrator and staff accounts with random passwords printed once in the server console. Record them securely and change each password after sign-in. The account email addresses are `admin@hospital.com` and `staff@hospital.com`. Existing database accounts are preserved by installation. In the supplied project database, the original sample passwords have been rotated and the replacement credentials are provided in the handover. Staff can manage patients, follow-ups, and callbacks; database backups and system settings are administrator-only.

---

## 6. Daily Hospital Operational Routine

1. **Morning (09:00 AM IST)**:
   - Reception staff logs in at `http://localhost:8000`.
   - Clicks **"Run Scheduler Now"** on the top navigation bar (or relies on the automated hourly background worker).
   - In offline mode, eligible reminders stay queued locally. FollowCare currently simulates message delivery and does not contact patients.
2. **During the Day**:
   - As patients arrive for their prescribed consultations, staff filters the queue by **"Due Today"** and clicks **"Check-In"** to record verified physical attendance.
   - For patients who cannot attend, staff resolves open callback tickets or reschedules them with a new doctor-prescribed date.
   - For no-shows after clinic closing hours, staff marks them as **"No-Show"**.
3. **Evening (Before Shutdown)**:
   - Navigate to **Settings** > **Database Backups & Maintenance**.
   - Click **"Create Instant Backup"** to capture an atomic, WAL-flushed snapshot of the day's records.

---

## 7. Backup & Disaster Recovery

- **Location**: Backups are stored in `D:\FollowCare\backups\`.
- **Naming Format**: `followcare_backup_YYYYMMDD_HHMMSS.db` and accompanying `.json` metadata file containing SHA-256 checksum and record count.
- **Restoration**:
  - In the web UI, an Administrator can click **"Restore"** beside any historical backup.
  - The system automatically takes a safety snapshot of the active database before overwriting.
  - On a replacement computer, copy the project folder and latest `.db` backup to `D:\FollowCare`, install if needed, then restore through the administrator Settings page.

## 8. Branding and Messaging Limitations

Alokik Hospital's logo is stored at `frontend/public/alokik-hospital-logo.png` and served locally. FollowCare's WhatsApp screen is a simulator; offline mode queues outbound messages and does not contact patients. Real WhatsApp or SMS delivery requires a separately configured provider and internet access. Reminder text omits diagnoses and medications, but patient names, clinicians, and follow-up dates are still sensitive health information; the hospital must approve consent wording and any external messaging workflow before enabling one.
