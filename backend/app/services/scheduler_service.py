import logging
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from app.models.followup import FollowUp
from app.services.notification_service import NotificationService
from app.schemas.config import SchedulerRunSummary

logger = logging.getLogger("SchedulerService")

class SchedulerService:
    @staticmethod
    def run_scheduler(
        db: Session,
        target_date: Optional[date] = None,
        remind_due_today: bool = True,
        remind_day_before: bool = True,
        include_overdue_catchup: bool = True
    ) -> SchedulerRunSummary:
        if not target_date:
            target_date = date.today()

        scanned = 0
        sent = 0
        skipped_opt_out = 0
        skipped_no_consent = 0
        skipped_already_sent = 0
        details = []

        # Rules to evaluate: (date_criteria, rule_code, stage_flag_name)
        jobs: List[Tuple[Any, str]] = []

        if remind_day_before:
            # T-1: Follow-ups tomorrow where T-1 reminder has not yet been sent
            t1_date = target_date + timedelta(days=1)
            t1_criteria = and_(
                FollowUp.prescribed_followup_date == t1_date,
                FollowUp.reminder_t1_sent == False,
                FollowUp.status.notin_(["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"])
            )
            jobs.append((t1_criteria, "DUE_TOMORROW"))

        if remind_due_today:
            # T-0: Follow-ups today where T-0 reminder has not yet been sent
            t0_criteria = and_(
                FollowUp.prescribed_followup_date == target_date,
                FollowUp.reminder_t0_sent == False,
                FollowUp.status.notin_(["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"])
            )
            jobs.append((t0_criteria, "DUE_TODAY"))

        if include_overdue_catchup:
            # Overdue catch-up: Follow-ups in the last 3 days where T-0 was missed (e.g. system downtime)
            overdue_start = target_date - timedelta(days=3)
            overdue_criteria = and_(
                FollowUp.prescribed_followup_date >= overdue_start,
                FollowUp.prescribed_followup_date < target_date,
                FollowUp.reminder_t0_sent == False,
                FollowUp.status.notin_(["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"])
            )
            jobs.append((overdue_criteria, "OVERDUE_CATCHUP"))

        for criteria, rule_code in jobs:
            followups: List[FollowUp] = db.query(FollowUp).filter(criteria).all()

            for flw in followups:
                scanned += 1
                try:
                    # Isolated per-item transaction boundary
                    msg, reason = NotificationService.send_followup_reminder(
                        db=db,
                        follow_up=flw,
                        rule_code=rule_code,
                        target_date=flw.prescribed_followup_date
                    )

                    if reason == "SENT_SUCCESSFULLY":
                        sent += 1
                        details.append(f"[{flw.id}] Sent reminder to {flw.patient.full_name} ({rule_code}).")
                    elif reason == "ALREADY_SENT_IDEMPOTENT":
                        skipped_already_sent += 1
                        details.append(f"[{flw.id}] Skipped: already sent for {rule_code}.")
                    elif reason == "OPTED_OUT_OR_REVOKED":
                        skipped_opt_out += 1
                        details.append(f"[{flw.id}] Skipped: patient opted out.")
                    elif reason == "NO_CONSENT_RECORD":
                        skipped_no_consent += 1
                        details.append(f"[{flw.id}] Skipped: no consent on file.")
                    else:
                        details.append(f"[{flw.id}] Skipped: {reason}.")

                except Exception as e:
                    db.rollback()
                    logger.exception(f"Error processing reminder for follow-up {flw.id}: {e}")
                    details.append(f"[{flw.id}] ERROR: {str(e)}")

        return SchedulerRunSummary(
            timestamp=datetime.utcnow().isoformat(),
            target_date=target_date.isoformat(),
            scanned_followups=scanned,
            reminders_sent=sent,
            skipped_opt_out=skipped_opt_out,
            skipped_no_consent=skipped_no_consent,
            skipped_already_sent=skipped_already_sent,
            details=details
        )
