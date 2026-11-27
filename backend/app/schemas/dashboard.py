from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class OperationalMetrics(BaseModel):
    total_registered_patients: int
    total_scheduled_followups: int
    followups_due_today: int
    upcoming_followups: int
    reminders_generated: int
    reminders_sent: int
    pending_responses: int
    open_callback_requests: int

class BusinessMetrics(BaseModel):
    patient_response_rate_percent: float
    followup_confirmation_rate_percent: float
    manual_calls_avoided: int
    estimated_staff_time_saved_minutes: float
    avg_call_duration_assumed_minutes: float

class DailyVolumePoint(BaseModel):
    date: str
    scheduled: int
    reminders_sent: int
    confirmed: int
    callbacks: int

class ResponseDistribution(BaseModel):
    type: str
    count: int

class DashboardMetricsResponse(BaseModel):
    operational: OperationalMetrics
    business: BusinessMetrics
    daily_volume: List[DailyVolumePoint]
    response_breakdown: List[ResponseDistribution]
