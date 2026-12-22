from typing import Optional
from pydantic import BaseModel, Field

class ReminderRulesConfig(BaseModel):
    remind_on_due_date: bool = True
    remind_one_day_before: bool = True
    interval_hours: int = 24
    active: bool = True
    avg_call_minutes: float = Field(default=5.0, ge=1, le=30)

class SchedulerRunSummary(BaseModel):
    timestamp: str
    target_date: str
    scanned_followups: int
    reminders_sent: int
    reminders_queued: int = 0
    skipped_opt_out: int
    skipped_no_consent: int
    skipped_already_sent: int
    details: list[str] = []
