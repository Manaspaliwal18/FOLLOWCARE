import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.audit import AuditLog

class AuditService:
    @staticmethod
    def log_event(
        db: Session,
        action: str,
        entity_type: str,
        entity_id: str,
        details: Dict[str, Any],
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        audit_record = AuditLog(
            id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
            user_id=user_id,
            user_email=user_email,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details_json=json.dumps(details, default=str),
            ip_address=ip_address,
            created_at=datetime.utcnow(),
        )
        db.add(audit_record)
        return audit_record
