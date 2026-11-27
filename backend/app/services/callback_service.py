import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.callback import CallbackTask
from app.models.followup import FollowUp
from app.schemas.callback import CallbackTaskUpdate
from app.services.audit_service import AuditService

def generate_callback_id() -> str:
    year = datetime.utcnow().year
    return f"CLB-{year}-{uuid.uuid4().hex[:6].upper()}"

class CallbackService:
    @staticmethod
    def create_task(
        db: Session,
        follow_up_id: str,
        reason: str,
        staff_notes: Optional[str] = None
    ) -> CallbackTask:
        # Check if an open callback task already exists for this follow-up
        existing = db.query(CallbackTask).filter(
            CallbackTask.follow_up_id == follow_up_id,
            CallbackTask.status.in_(["OPEN", "IN_PROGRESS"])
        ).first()
        if existing:
            return existing

        task_id = generate_callback_id()
        task = CallbackTask(
            id=task_id,
            follow_up_id=follow_up_id,
            callback_reason=reason,
            status="OPEN",
            staff_notes=staff_notes,
            created_at=datetime.utcnow()
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def list_tasks(
        db: Session,
        status: Optional[str] = None,
        assigned_staff: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[CallbackTask]:
        query = db.query(CallbackTask)
        if status:
            query = query.filter(CallbackTask.status == status)
        if assigned_staff:
            query = query.filter(CallbackTask.assigned_staff == assigned_staff)
        return query.order_by(CallbackTask.created_at.desc()).offset(skip).limit(limit).all()

    @staticmethod
    def update_task(
        db: Session,
        task_id: str,
        update_in: CallbackTaskUpdate,
        new_prescribed_date: Optional[date] = None,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> Optional[CallbackTask]:
        task = db.query(CallbackTask).filter(CallbackTask.id == task_id).first()
        if not task:
            return None

        update_data = update_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(task, field, value)

        if update_in.status == "COMPLETED" and not task.resolved_at:
            task.resolved_at = datetime.utcnow()
            
            # If a new date was given for a reschedule callback, reschedule the follow-up
            follow_up = task.follow_up
            if follow_up and new_prescribed_date:
                from app.services.followup_service import FollowUpService
                FollowUpService.reschedule_followup(
                    db=db,
                    followup_id=follow_up.id,
                    new_prescribed_date=new_prescribed_date,
                    reason=f"Rescheduled via callback ticket {task.id}: {task.resolution_outcome}",
                    user_id=user_id,
                    user_email=user_email
                )
            elif follow_up and task.resolution_outcome == "Patient already consulted doctor":
                follow_up.status = "COMPLETED"
                follow_up.updated_at = datetime.utcnow()

        AuditService.log_event(
            db=db,
            action="CALLBACK_TASK_UPDATED",
            entity_type="CALLBACK",
            entity_id=task.id,
            details={
                "status": task.status,
                "assigned_staff": task.assigned_staff,
                "outcome": task.resolution_outcome,
                "new_prescribed_date": str(new_prescribed_date) if new_prescribed_date else None
            },
            user_id=user_id,
            user_email=user_email
        )

        db.commit()
        db.refresh(task)
        return task
