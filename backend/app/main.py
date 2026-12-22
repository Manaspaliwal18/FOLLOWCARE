import logging
from contextlib import asynccontextmanager
import os
import secrets
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.db.migrations import upgrade_schema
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
            admin_password = secrets.token_urlsafe(18)
            staff_password = secrets.token_urlsafe(18)
            admin_user = User(
                email="admin@hospital.com",
                hashed_password=hash_password(admin_password),
                full_name="Hospital Administrator",
                role="ADMIN",
                is_active=True
            )
            staff_user = User(
                email="staff@hospital.com",
                hashed_password=hash_password(staff_password),
                full_name="Staff Coordinator",
                role="STAFF",
                is_active=True
            )
            db.add(admin_user)
            db.add(staff_user)
            db.commit()
            logger.warning(
                "First-run credentials (change after login): admin@hospital.com / %s; staff@hospital.com / %s",
                admin_password,
                staff_password,
            )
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
    applied_migrations = upgrade_schema(engine)
    if applied_migrations:
        logger.info("Applied local database migrations: %s", ", ".join(applied_migrations))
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
    "http://localhost:8000",
    "http://127.0.0.1:8000",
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
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.exception("Database health check failed")
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "hospital": settings.HOSPITAL_NAME,
        "database": "sqlite_connected"
    }

# Offline Single-Port Frontend Serving (when frontend/dist exists)
dist_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
if os.path.exists(dist_dir) and os.path.isdir(dist_dir):
    assets_dir = os.path.join(dist_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="API route not found")
        requested_file = os.path.realpath(os.path.join(dist_dir, full_path))
        dist_real = os.path.realpath(dist_dir)
        if full_path and requested_file.startswith(dist_real + os.sep) and os.path.isfile(requested_file):
            return FileResponse(requested_file)
        index_file = os.path.join(dist_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Index not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
