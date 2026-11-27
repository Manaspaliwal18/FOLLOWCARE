# FollowCare — Hospital Patient Follow-Up Automation SaaS

FollowCare is a focused, clinical SaaS platform designed to eliminate repetitive hospital follow-up calling work. It automates patient outreach when doctor-prescribed follow-up dates arrive, tracks patient responses via a simulated WhatsApp engine, and routes patients needing human assistance directly to a dedicated staff callback triage desk.

---

## 🏥 Architecture & Core Concepts

### 1. The Core Problem & Solution
- **The Problem**: Hospital staff manually dial hundreds of discharged or outpatients every day to ask, *"Are you coming for your follow-up with Dr. X?"* Most patients either confirm easily or don't answer, consuming hours of valuable clinical time.
- **The Solution**: 
  1. Automated reminder scheduling identifies upcoming prescribed dates.
  2. Dispatches zero-PHI personalized WhatsApp messages with interactive response buttons.
  3. Patients who self-confirm are marked **"Manual Call Avoided"**.
  4. Only patients requesting phone callbacks or appointment rescheduling enter the **Staff Callback Desk**.

### 2. Healthcare Privacy & Compliance Invariants
- **Zero-PHI Compliance**: Messages contain **no diagnosis, symptom, or medication names**. Only patient name, doctor name, and date are formatted.
- **Consent-First Architecture**: Every patient has a `COMMUNICATION_CONSENT` state. If `REVOKED`, the scheduler strictly suppresses reminder generation.
- **Instant Unsubscribe (STOP)**: When a patient replies `"STOP"` or `"Unsubscribe"`, consent is immediately revoked, and an audit trail entry is recorded.
- **Strict Idempotency**: Each message computes a deterministic hash key (`follow_up_id:rule:target_date`). The scheduler can run repeatedly without duplicate messages being sent to patients.
- **Multi-Visit Support**: A single patient can have multiple visits and separate follow-ups over time without cross-contamination.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0
- **Database**: SQLite with Write-Ahead Logging (`PRAGMA journal_mode=WAL`) & enforced foreign keys (`PRAGMA foreign_keys=ON`)
- **Frontend**: React 18, TypeScript, Tailwind CSS, Lucide React, Recharts
- **Simulation**: Zero external paid API dependencies — includes an interactive iPhone WhatsApp simulator

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.11+
- Node.js LTS (v20+ / v26+)

### 1. Launch Both Backend & Frontend in One Command
From the root `d:\FollowCare` folder, run:

```powershell
python run_app.py
```

This starts:
- **FastAPI Backend**: [http://127.0.0.1:8000](http://127.0.0.1:8000) (Interactive Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
- **Web Dashboard**: [http://localhost:5173](http://localhost:5173)

---

## 🧪 Testing the 15 Required Scenarios

The backend includes a comprehensive pytest suite verifying all 15 scenarios:

```powershell
$env:PYTHONPATH = "D:\FollowCare\backend"
python -m pytest backend/tests/test_services.py -v
```

### Scenario Walkthrough in the Web UI:

| # | Scenario | How to Verify in FollowCare |
|---|---|---|
| **1** | **Register Patient** | Go to **Patients** tab $\rightarrow$ Click **"Register New Patient"** $\rightarrow$ Fill name, mobile, doctor, department, and consent. |
| **2** | **Multiple Follow-ups** | On any patient row, click **"Add Follow-up"** multiple times with different dates and doctors. |
| **3 & 4** | **Due Today & Upcoming** | Go to **Follow-ups Queue** $\rightarrow$ Toggle segmented buttons between **"Due Today"** and **"Upcoming"**. |
| **5** | **Generate Reminders** | Click **"Run Scheduler Now"** in the top navigation bar. It scans and delivers reminders to eligible patients. |
| **6** | **Scheduler Idempotency** | Click **"Run Scheduler Now"** again. Notice the result: `0 reminders sent, N skipped (already sent)`. Zero duplicates! |
| **7 & 8** | **Opt-Out / Consent Skip** | In the **Patients** table, click the red toggle button to revoke a patient's consent. Run scheduler $\rightarrow$ Notice that patient is skipped with `skipped_opt_out`. |
| **9 & 10** | **Delivery & Status Toggle** | In the **WhatsApp Simulator**, toggle the message delivery status between `DELIVERED` and `FAILED` to simulate carrier errors. |
| **11** | **Patient Confirmation** | In the **WhatsApp Simulator**, click **"1 - I will visit"**. Notice the follow-up status turns to `CONFIRMED`, and **Manual Calls Avoided** increments on the Dashboard! |
| **12** | **Callback Creation** | In the **WhatsApp Simulator**, click **"2 - Please call me"** or type a message. A new ticket immediately appears in the **Callback Desk**! |
| **13** | **Resolve Callback** | Go to **Callback Desk** $\rightarrow$ Click **"Claim Ticket"** $\rightarrow$ Click **"Resolve Call"** $\rightarrow$ Enter staff call notes and save. |
| **14** | **Unsubscribe (STOP)** | In the simulator, click **"Reply STOP"**. The patient's consent flips to `REVOKED` and reminders are suppressed. |
| **15** | **Dashboard Metrics** | Go to **Dashboard** $\rightarrow$ Verify **Manual Calls Avoided**, **Staff Time Saved**, response percentages, and Recharts daily volume curves. |

---

## 📁 Directory Structure

```text
FollowCare/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # REST endpoints (patients, followups, scheduler, callbacks, simulator, dashboard)
│   │   ├── core/                # Config and SQLite database session with WAL & FK pragmas
│   │   ├── models/              # SQLAlchemy 2.0 ORM models (Patient, FollowUp, MessageLog, Response, CallbackTask)
│   │   ├── schemas/             # Pydantic v2 validation models
│   │   ├── services/            # Pure domain services (Scheduler, Notification, Response, Callback, Dashboard)
│   │   ├── db/seed.py           # Realistic fictional dataset generator (20 clinical scenarios)
│   │   └── main.py              # FastAPI app and APScheduler background runner
│   ├── tests/test_services.py   # Complete 10-suite unit test covering all 15 scenarios
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts        # Typed Axios API client
│   │   ├── components/          # Clean, modular React components
│   │   │   ├── layout/          # Sidebar, Header with "Run Scheduler" CTA
│   │   │   ├── dashboard/       # MetricsGrid, VolumeChart (Recharts)
│   │   │   ├── patients/        # Patient list and registration modal
│   │   │   ├── followups/       # Follow-up queue with filters and date presets
│   │   │   ├── callbacks/       # Dedicated staff triage desk and resolution modal
│   │   │   ├── simulator/       # Interactive iPhone WhatsApp mockup
│   │   │   └── settings/        # Configurable rules and time saved assumptions
│   │   ├── types/index.ts       # Shared TypeScript interfaces
│   │   ├── App.tsx              # Application shell and tab router
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
├── run_app.py                   # Single-command launcher for both servers
└── README.md
```
