from typing import Optional
from pydantic import BaseModel

class ReminderRulesConfig(BaseModel):
    remind_on_due_date: bool = True
    remind_one_day_before: bool = True
    interval_hours: int = 24
    active: bool = True

class SchedulerRunSummary(BaseModel):
    timestamp: str
    target_date: str
    scanned_followups: int
    reminders_sent: int
    skipped_opt_out: int
    skipped_no_consent: int
    skipped_already_sent: int
    details: list[str] = []
