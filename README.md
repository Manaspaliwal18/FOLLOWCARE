<div align="center">

<img src="frontend/public/alokik-hospital-logo.png" width="90" alt="Alokik Hospital logo" />

# FollowCare

### Beyond the Consultation.

**Hospital Patient Follow-up Management System**

Built for Alokik Hospital, Udaipur · A product by Manas Paliwal

[Overview](#overview) · [Watch the walkthrough](#product-walkthrough) · [Quick start](#quick-start) · [Workflow](#how-it-works) · [Deployment](#hospital-deployment)

</div>

---

## Overview

FollowCare helps hospital teams organize prescribed follow-ups, simulate WhatsApp reminders, record patient responses, and manage callback requests from one local workspace.

Hospital staff can spend less time manually confirming visits and focus their calls on patients who request assistance.

## Product walkthrough

Watch the system move from the dashboard through scheduling, patient responses, and the callback desk.

[![FollowCare landing page — click to watch the walkthrough](frontend/public/followcare-landing.png)](https://raw.githubusercontent.com/Manaspaliwal18/FOLLOWCARE/main/frontend/public/followcare-working.mp4)

<video controls playsinline width="480" src="https://raw.githubusercontent.com/Manaspaliwal18/FOLLOWCARE/main/frontend/public/followcare-working.mp4">
  FollowCare product walkthrough
</video>

**[▶ Watch FollowCare Working](https://raw.githubusercontent.com/Manaspaliwal18/FOLLOWCARE/main/frontend/public/followcare-working.mp4)** · [Download video](https://github.com/Manaspaliwal18/FOLLOWCARE/raw/refs/heads/main/frontend/public/followcare-working.mp4)

GitHub may not preview the MP4 in its file browser. Use the link above to open the video directly.

The video is included in the repository at `frontend/public/followcare-working.mp4`. You can also play it on the landing page under **See How It Works**. The walkthrough contains synthetic example data.

## How it works

```text
Staff signs in
      |
      v
Prescribed follow-up scheduled
      |
      v
Scheduler queues eligible reminders
      |
      v
WhatsApp simulator presents response options
      |
      +-- Confirm visit ----------> Manual Call Avoided
      |
      +-- Callback / reschedule --> Staff Callback Desk
```

1. Register a patient and record communication consent.
2. Add a prescribed follow-up date.
3. Select **Run Scheduler Now**, or let the background scheduler evaluate due follow-ups.
4. Open the WhatsApp simulator to try **1 - I will visit** or request assistance.
5. Claim and resolve requests in the Staff Callback Desk.
6. Record physical check-in or no-show separately from a patient's confirmation.

## Features

| Workspace | What it does |
| --- | --- |
| Landing page | Introduces FollowCare and provides access to staff login and the dashboard |
| Dashboard | Shows follow-up activity, confirmations, manual calls avoided, and callback workload |
| Patients | Manages patient records, consent, and prescribed follow-ups |
| Follow-ups Queue | Tracks upcoming and due visits, responses, and attendance |
| WhatsApp Simulator | Demonstrates reminder delivery states and interactive patient replies |
| Staff Callback Desk | Lets staff claim and resolve callback and rescheduling requests |
| Settings | Provides hospital configuration and administrative maintenance tools |

**Delivery note:** WhatsApp is simulated locally. FollowCare does not send real WhatsApp or SMS messages through the simulator.

## Quick start

### Requirements

- Python 3.11 or newer
- Node.js LTS with npm
- VS Code or another terminal editor

Open the project folder in VS Code. Use two terminals for development.

### Terminal 1 — Backend

From the project root, install Python dependencies if needed, then start FastAPI.

```powershell
cd D:\FollowCare
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

- API documentation — [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Terminal 2 — Frontend

```powershell
cd D:\FollowCare\frontend
npm.cmd install
npm.cmd run dev
```

- Open the **Local** URL printed by Vite, usually [http://localhost:5173](http://localhost:5173).
- If the port is occupied, Vite may choose another port. Keep both terminals open.
- On Windows, `npm.cmd` also works when PowerShell cannot run `npm.ps1`.

Alternatively, run `python run_app.py` from the project root to launch both development services.

## Hospital deployment

For the offline-first Windows installation:

1. Run `install_hospital.bat` once to install dependencies and build the frontend.
2. Run `run_hospital.bat` for daily use.
3. Open [http://localhost:8000](http://localhost:8000).

The built frontend is served by FastAPI on the same port. See [DEPLOYMENT.md](DEPLOYMENT.md) for installation, backups, restoration, and optional Windows startup instructions.

## Technology

| Layer | Stack |
| --- | --- |
| Interface | React 18, TypeScript, Vite, Tailwind CSS |
| Visual components | Lucide React, Recharts |
| API | Python, FastAPI, Pydantic |
| Persistence | SQLite, SQLAlchemy |
| Scheduling | APScheduler |

## Project structure

```text
FollowCare/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   ├── core/             # Configuration and maintenance
│   │   ├── db/               # Database initialization and migrations
│   │   ├── models/           # Database models
│   │   ├── schemas/          # Request and response models
│   │   └── services/         # Follow-ups, reminders and callbacks
│   ├── tests/                # Backend regression tests
│   └── requirements.txt
├── frontend/
│   ├── public/               # Hospital branding and walkthrough video
│   └── src/
│       ├── api/              # API client
│       └── components/       # Landing page and staff workspace
├── run_app.py                # Development launcher
├── install_hospital.bat      # Windows installation
├── run_hospital.bat          # Daily launch
└── DEPLOYMENT.md
```

## Testing

Run backend tests from the project root:

```powershell
$env:PYTHONPATH = "$PWD\backend"
python -m pytest backend/tests -v
```

Build the frontend:

```powershell
cd frontend
npm.cmd run build
```

For a manual walkthrough, use fictional test records. Schedule a follow-up, run the scheduler, simulate a confirmation, then simulate a callback request and resolve its ticket.

## Data handling

FollowCare stores hospital records locally. Use appropriate access controls and protect database backups. Reminder content is kept minimal, and revoked communication consent suppresses reminders. Keep real patient information out of screenshots, videos, and public repositories.

## Further reading

- [Deployment guide](DEPLOYMENT.md)
- [Project progress](FOLLOWCARE_PROGRESS.md)
- [Test report](TEST_REPORT.md)
- [Changelog](CHANGELOG.md)

---

<div align="center">

**Login. Schedule. Remind. Confirm.**

Built for Alokik Hospital, Udaipur · A product by Manas Paliwal

</div>
