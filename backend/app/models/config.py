from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text
from app.core.database import Base

class SystemConfig(Base):
    __tablename__ = "system_configs"

    key = Column(String(64), primary_key=True)
    value_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
