import hashlib
from datetime import date
from app.core.config import settings

class WhatsAppSimulator:
    @staticmethod
    def generate_idempotency_key(follow_up_id: str, rule_code: str, target_date: date) -> str:
        raw_key = f"{follow_up_id}:{rule_code}:{target_date.isoformat()}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    @staticmethod
    def render_reminder_template(patient_name: str, doctor_name: str, follow_up_date: date) -> str:
        # Avoid clinical details. Names, clinician, and appointment dates remain sensitive.
        return (
            f"Hello {patient_name},\n\n"
            f"This is a gentle reminder from {settings.HOSPITAL_NAME}. "
            f"Your doctor-recommended follow-up with Dr. {doctor_name} is scheduled for "
            f"{follow_up_date.strftime('%A, %d %B %Y')}.\n\n"
            f"Please reply with one of the following numbers or tap an option:\n"
            f"1 - I will visit\n"
            f"2 - Please call me\n"
            f"3 - I need to reschedule\n"
            f"4 - I have already visited\n\n"
            f"Reply STOP to unsubscribe from future reminders."
        )
