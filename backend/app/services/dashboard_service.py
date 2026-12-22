from datetime import datetime, date, timedelta
import json
from typing import Optional, List, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct
from app.models.patient import Patient
from app.models.followup import FollowUp
from app.models.message import MessageLog
from app.models.response import PatientResponse
from app.models.callback import CallbackTask
from app.models.config import SystemConfig
from app.core.config import settings
from app.core.timezone import get_hospital_today
from app.schemas.dashboard import (
    DashboardMetricsResponse,
    OperationalMetrics,
    BusinessMetrics,
    DailyVolumePoint,
    ResponseDistribution
)

class DashboardService:
    @staticmethod
    def get_dashboard_metrics(
        db: Session,
        department: Optional[str] = None
    ) -> DashboardMetricsResponse:
        today = get_hospital_today()

        # Base queries with optional department filter
        patient_query = db.query(Patient)
        followup_query = db.query(FollowUp)
        if department:
            patient_query = patient_query.filter(Patient.department == department)
            followup_query = followup_query.filter(FollowUp.department == department)

        total_patients = patient_query.count()
        total_followups = followup_query.count()
        
        due_today = followup_query.filter(FollowUp.prescribed_followup_date == today).count()
        upcoming = followup_query.filter(FollowUp.prescribed_followup_date > today).count()
        
        # Reminders sent
        msg_query = db.query(MessageLog)
        if department:
            msg_query = msg_query.join(FollowUp).filter(FollowUp.department == department)
        reminders_sent = msg_query.count()

        # Follow-ups currently awaiting a response
        pending_responses = followup_query.filter(FollowUp.status == "REMINDER_SENT").count()

        # Open callbacks
        callback_query = db.query(CallbackTask).filter(CallbackTask.status == "OPEN")
        if department:
            callback_query = callback_query.join(FollowUp).filter(FollowUp.department == department)
        open_callbacks = callback_query.count()

        # Confirmed visits
        confirmed_count = followup_query.filter(FollowUp.status == "CONFIRMED").count()

        # Manual calls avoided (strictly counted where patient self-confirmed or staff verified)
        calls_avoided = followup_query.filter(FollowUp.manual_call_avoided == True).count()

        # Distinct patient metrics (prevents 450% response rate bug!)
        reminded_patients_q = db.query(func.count(distinct(FollowUp.patient_id))).join(MessageLog)
        responded_patients_q = db.query(func.count(distinct(FollowUp.patient_id))).join(PatientResponse)
        if department:
            reminded_patients_q = reminded_patients_q.filter(FollowUp.department == department)
            responded_patients_q = responded_patients_q.filter(FollowUp.department == department)

        distinct_reminded = reminded_patients_q.scalar() or 0
        distinct_responded = responded_patients_q.scalar() or 0

        response_rate = round((distinct_responded / distinct_reminded * 100), 1) if distinct_reminded > 0 else 0.0
        response_rate = min(response_rate, 100.0)

        confirmation_rate = round((confirmed_count / total_followups * 100), 1) if total_followups > 0 else 0.0
        confirmation_rate = min(confirmation_rate, 100.0)

        avg_minutes = settings.DEFAULT_AVG_CALL_MINUTES
        rules = db.query(SystemConfig).filter(SystemConfig.key == "REMINDER_RULES").first()
        if rules:
            try:
                avg_minutes = float(json.loads(rules.value_json).get("avg_call_minutes", avg_minutes))
            except (TypeError, ValueError, AttributeError):
                pass
        time_saved = round(calls_avoided * avg_minutes, 1)

        operational = OperationalMetrics(
            total_registered_patients=total_patients,
            total_scheduled_followups=total_followups,
            followups_due_today=due_today,
            upcoming_followups=upcoming,
            reminders_generated=reminders_sent,
            reminders_sent=reminders_sent,
            pending_responses=pending_responses,
            open_callback_requests=open_callbacks
        )

        business = BusinessMetrics(
            patient_response_rate_percent=response_rate,
            followup_confirmation_rate_percent=confirmation_rate,
            manual_calls_avoided=calls_avoided,
            estimated_staff_time_saved_minutes=time_saved,
            avg_call_duration_assumed_minutes=avg_minutes
        )

        # 7-day daily volume curve
        daily_volume: List[DailyVolumePoint] = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_str = day.strftime("%b %d")

            d_scheduled = followup_query.filter(FollowUp.prescribed_followup_date == day).count()
            d_sent = msg_query.filter(func.date(MessageLog.sent_at) == day).count()
            d_confirmed = followup_query.filter(
                FollowUp.prescribed_followup_date == day,
                FollowUp.status == "CONFIRMED"
            ).count()
            d_callbacks = callback_query.filter(func.date(CallbackTask.created_at) == day).count()

            daily_volume.append(
                DailyVolumePoint(
                    date=day_str,
                    scheduled=d_scheduled,
                    reminders_sent=d_sent,
                    confirmed=d_confirmed,
                    callbacks=d_callbacks
                )
            )

        # Response distribution
        resp_query = db.query(PatientResponse)
        if department:
            resp_query = resp_query.join(FollowUp).filter(FollowUp.department == department)

        response_types = [
            ("Confirmed Visit", "VISIT_CONFIRMED"),
            ("Callback Requested", "CALLBACK_REQUESTED"),
            ("Reschedule Requested", "RESCHEDULE_REQUESTED"),
            ("Already Visited", "ALREADY_VISITED"),
            ("Opted Out (STOP)", "STOP_OPT_OUT"),
            ("Unclear / Other", "UNCLEAR")
        ]
        response_breakdown: List[ResponseDistribution] = []
        for label, rtype in response_types:
            cnt = resp_query.filter(PatientResponse.response_type == rtype).count()
            response_breakdown.append(ResponseDistribution(type=label, count=cnt))

        return DashboardMetricsResponse(
            operational=operational,
            business=business,
            daily_volume=daily_volume,
            response_breakdown=response_breakdown
        )
