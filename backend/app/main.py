import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.models.user import User
from app.core.security import hash_password
from app.api.v1.router import api_router
from app.services.scheduler_service import SchedulerService

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("FollowCare")

# Create database tables
Base.metadata.create_all(bind=engine)

def seed_default_users():
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            admin_user = User(
                email="admin@hospital.com",
                hashed_password=hash_password("Admin@123"),
                full_name="Hospital Administrator",
                role="ADMIN",
                is_active=True
            )
            staff_user = User(
                email="staff@hospital.com",
                hashed_password=hash_password("Staff@123"),
                full_name="Staff Coordinator",
                role="STAFF",
                is_active=True
            )
            db.add(admin_user)
            db.add(staff_user)
            db.commit()
            logger.info("Seeded default users: admin@hospital.com and staff@hospital.com")
    finally:
        db.close()

# Scheduled recurring task runner
def scheduled_check_due_followups():
    logger.info("Running automated periodic follow-up reminder scan...")
    db = SessionLocal()
    try:
        summary = SchedulerService.run_scheduler(db=db)
        logger.info(f"Scheduler run completed: {summary.reminders_sent} sent, {summary.skipped_already_sent} skipped.")
    except Exception as e:
        logger.error(f"Error during periodic scheduler scan: {e}")
    finally:
        db.close()

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing FollowCare platform...")
    seed_default_users()
    scheduler.add_job(scheduled_check_due_followups, "interval", hours=1, id="followup_check")
    scheduler.start()
    yield
    # Shutdown
    logger.info("Shutting down FollowCare background scheduler...")
    scheduler.shutdown(wait=False)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Hospital Patient Follow-up Automation SaaS Platform API",
    version="1.0.0",
    lifespan=lifespan
)

# Explicit secure CORS: do not allow wildcard origin with credentials
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Register API v1 routes
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "database": "sqlite_connected"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
