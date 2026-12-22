from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    patients,
    followups,
    scheduler,
    callbacks,
    simulator,
    dashboard,
    system
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(patients.router, prefix="/patients", tags=["Patients"])
api_router.include_router(followups.router, prefix="/follow-ups", tags=["Follow-ups"])
api_router.include_router(scheduler.router, prefix="/scheduler", tags=["Scheduler"])
api_router.include_router(callbacks.router, prefix="/callbacks", tags=["Callbacks"])
api_router.include_router(simulator.router, prefix="/simulator", tags=["Simulator"])
api_router.include_router(system.router, prefix="/system", tags=["System"])
