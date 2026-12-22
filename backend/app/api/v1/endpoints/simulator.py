from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.message import MessageLog
from app.models.followup import FollowUp
from app.schemas.message import MessageLogResponse
from app.services.notification_service import NotificationService
from app.services.response_service import ResponseService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

class SimulatedResponsePayload(BaseModel):
    follow_up_id: str
    action_text: str  # e.g., "1", "2", "3", "4", "STOP", or custom message
    message_log_id: Optional[str] = None

class MessageStatusUpdate(BaseModel):
    delivery_status: str  # DELIVERED, READ, FAILED
    error_detail: Optional[str] = None

@router.get("/messages", response_model=List[MessageLogResponse])
def get_simulated_messages(
    follow_up_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(MessageLog)
    if follow_up_id:
        query = query.filter(MessageLog.follow_up_id == follow_up_id)
    
    msgs = query.order_by(MessageLog.sent_at.desc()).limit(limit).all()
    results = []
    for m in msgs:
        flw = m.follow_up
        patient = flw.patient if flw else None
        results.append(
            MessageLogResponse(
                id=m.id,
                follow_up_id=m.follow_up_id,
                channel=m.channel,
                idempotency_key=m.idempotency_key,
                template_code=m.template_code,
                message_content=m.message_content,
                delivery_status=m.delivery_status,
                error_detail=m.error_detail,
                sent_at=m.sent_at,
                patient_name=patient.full_name if patient else None,
                patient_phone=patient.phone_number if patient else None
            )
        )
    return results

@router.post("/send-manual", response_model=MessageLogResponse)
def send_manual_reminder(
    follow_up_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    follow_up = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not follow_up:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Follow-up with ID '{follow_up_id}' not found"
        )

    # Invariant: Disallow sending reminders to confirmed, completed, or cancelled follow-ups
    if follow_up.status in ["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot send reminder: follow-up is already in '{follow_up.status}' state."
        )

    msg, reason = NotificationService.send_followup_reminder(
        db=db,
        follow_up=follow_up,
        rule_code="MANUAL_TRIGGER",
        is_manual=True
    )

    if not msg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot send reminder: {reason}"
        )

    patient = follow_up.patient
    return MessageLogResponse(
        id=msg.id,
        follow_up_id=msg.follow_up_id,
        channel=msg.channel,
        idempotency_key=msg.idempotency_key,
        template_code=msg.template_code,
        message_content=msg.message_content,
        delivery_status=msg.delivery_status,
        error_detail=msg.error_detail,
        sent_at=msg.sent_at,
        patient_name=patient.full_name if patient else None,
        patient_phone=patient.phone_number if patient else None
    )

@router.post("/patient-response")
def simulate_patient_response(
    payload: SimulatedResponsePayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    try:
        return ResponseService.process_patient_reply(
            db=db,
            follow_up_id=payload.follow_up_id,
            raw_text=payload.action_text,
            message_log_id=payload.message_log_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.patch("/messages/{message_id}/status")
def update_message_status(
    message_id: str,
    status_update: MessageStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    msg = db.query(MessageLog).filter(MessageLog.id == message_id).first()
    if not msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Message with ID '{message_id}' not found"
        )
    msg.delivery_status = status_update.delivery_status
    if status_update.error_detail:
        msg.error_detail = status_update.error_detail
    db.commit()
    return {"message_id": msg.id, "delivery_status": msg.delivery_status}

@router.get("/outbox", response_model=List[MessageLogResponse])
def get_outbox_messages(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    queued = NotificationService.get_outbox(db=db, limit=limit)
    results = []
    for m in queued:
        flw = m.follow_up
        patient = flw.patient if flw else None
        results.append(
            MessageLogResponse(
                id=m.id,
                follow_up_id=m.follow_up_id,
                channel=m.channel,
                idempotency_key=m.idempotency_key,
                template_code=m.template_code,
                message_content=m.message_content,
                delivery_status=m.delivery_status,
                error_detail=m.error_detail,
                is_offline_queued=m.is_offline_queued,
                queue_reason=m.queue_reason,
                created_at=m.created_at,
                sent_at=m.sent_at,
                delivered_at=m.delivered_at,
                patient_name=patient.full_name if patient else None,
                patient_phone=patient.phone_number if patient else None
            )
        )
    return results

@router.post("/outbox/flush")
def flush_outbox_queue(
    force: bool = Query(False, description="Force simulator dispatch outside quiet hours; offline mode is always respected"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = NotificationService.flush_outbox(db=db, force=force)
    return result
