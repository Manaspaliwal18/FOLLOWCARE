import os
from pathlib import Path
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATABASE_URL = f"sqlite:///{(PROJECT_ROOT / 'followcare.db').as_posix()}"
DEFAULT_BACKUP_DIR = str(PROJECT_ROOT / "backups")

class Settings(BaseModel):
    PROJECT_NAME: str = "FollowCare"
    API_V1_STR: str = "/api/v1"
    # Anchor local files to the project so launchers started from another working
    # directory cannot silently create a second, empty hospital database.
    DATABASE_URL: str = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    HOSPITAL_NAME: str = os.getenv("HOSPITAL_NAME", "Alokik Hospital")
    HOSPITAL_PHONE: str = os.getenv("HOSPITAL_PHONE", "+91 98295 99888")
    HOSPITAL_EMAIL: str = os.getenv("HOSPITAL_EMAIL", "alokikhospital99@gmail.com")
    HOSPITAL_ADDRESS: str = os.getenv(
        "HOSPITAL_ADDRESS",
        "S. N. Complex, Airport Road, Transport Nagar, Udaipur, Rajasthan, India",
    )
    HOSPITAL_WEBSITE: str = os.getenv("HOSPITAL_WEBSITE", "https://alokikhospital.com/")
    HOSPITAL_LOGO: str = "/alokik-hospital-logo.png"
    HOSPITAL_TIMEZONE: str = os.getenv("HOSPITAL_TIMEZONE", "Asia/Kolkata")
    DEFAULT_AVG_CALL_MINUTES: float = 5.0

    # Send window / Quiet hours (IST 24-hr format)
    # Active dispatch window: 09:00 to 19:00 IST
    QUIET_HOURS_START: int = 19  # 7:00 PM
    QUIET_HOURS_END: int = 9     # 9:00 AM

    # Offline First settings
    OFFLINE_MODE: bool = os.getenv("OFFLINE_MODE", "false").lower() in ("true", "1", "yes")
    ENFORCE_QUIET_HOURS: bool = os.getenv("ENFORCE_QUIET_HOURS", "false").lower() in ("true", "1", "yes")
    BACKUP_DIR: str = os.getenv("BACKUP_DIR", DEFAULT_BACKUP_DIR)

settings = Settings()
