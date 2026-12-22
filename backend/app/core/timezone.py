from datetime import datetime, date
from typing import Optional
from zoneinfo import ZoneInfo
from app.core.config import settings

def get_hospital_timezone() -> ZoneInfo:
    return ZoneInfo(settings.HOSPITAL_TIMEZONE)

def get_hospital_now() -> datetime:
    """Returns current wall-clock datetime in hospital's configured timezone (e.g. Asia/Kolkata)."""
    return datetime.now(get_hospital_timezone())

def get_hospital_today() -> date:
    """Returns the current calendar date in hospital's configured timezone."""
    return get_hospital_now().date()

def is_within_send_window(dt: Optional[datetime] = None) -> bool:
    """
    Checks if the time is within the allowed outbound patient communication window.
    Default: 09:00 AM to 07:00 PM (19:00) IST.
    Prevents calling or messaging patients during sleep/quiet hours.
    """
    check_time = dt or get_hospital_now()
    hour = check_time.hour
    return settings.QUIET_HOURS_END <= hour < settings.QUIET_HOURS_START
