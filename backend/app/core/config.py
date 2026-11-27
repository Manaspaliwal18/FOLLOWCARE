import os
from pydantic import BaseModel

class Settings(BaseModel):
    PROJECT_NAME: str = "FollowCare"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./followcare.db")
    HOSPITAL_NAME: str = os.getenv("HOSPITAL_NAME", "City Care Hospital")
    DEFAULT_AVG_CALL_MINUTES: float = 5.0

settings = Settings()
