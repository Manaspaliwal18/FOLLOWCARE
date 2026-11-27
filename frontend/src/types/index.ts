export interface Consent {
  id: number;
  patient_id: string;
  channel: string;
  consent_status: 'GRANTED' | 'REVOKED';
  consent_given_at: string;
  consent_revoked_at?: string;
}

export interface Patient {
  id: string;
  full_name: string;
  phone_number: string;
  doctor_name: string;
  department: string;
  hospital_branch: string;
  visit_date: string;
  created_at: string;
  consents: Consent[];
  follow_up_count?: number;
}

export type FollowUpStatus =
  | 'PENDING'
  | 'REMINDER_SENT'
  | 'CONFIRMED'
  | 'CALLBACK_REQUESTED'
  | 'RESCHEDULE_REQUESTED'
  | 'PENDING_STAFF_VERIFICATION'
  | 'COMPLETED'
  | 'CANCELLED';

export interface FollowUp {
  id: string;
  patient_id: string;
  doctor_name: string;
  department: string;
  visit_date: string;
  prescribed_followup_date: string;
  status: FollowUpStatus;
  manual_call_avoided: boolean;
  internal_notes?: string;
  created_at: string;
  updated_at: string;
  patient_name?: string;
  patient_phone?: string;
}

export interface MessageLog {
  id: string;
  follow_up_id: string;
  channel: string;
  idempotency_key: string;
  template_code: string;
  message_content: string;
  delivery_status: 'QUEUED' | 'SENT' | 'DELIVERED' | 'READ' | 'FAILED';
  error_detail?: string;
  sent_at: string;
  patient_name?: string;
  patient_phone?: string;
}

export interface CallbackTask {
  id: string;
  follow_up_id: string;
  callback_reason: string;
  status: 'OPEN' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';
  assigned_staff?: string;
  staff_notes?: string;
  resolution_outcome?: string;
  created_at: string;
  resolved_at?: string;
  patient_name?: string;
  patient_phone?: string;
  doctor_name?: string;
  prescribed_followup_date?: string;
}

export interface OperationalMetrics {
  total_registered_patients: number;
  total_scheduled_followups: number;
  followups_due_today: number;
  upcoming_followups: number;
  reminders_generated: number;
  reminders_sent: number;
  pending_responses: number;
  open_callback_requests: number;
}

export interface BusinessMetrics {
  patient_response_rate_percent: number;
  followup_confirmation_rate_percent: number;
  manual_calls_avoided: number;
  estimated_staff_time_saved_minutes: number;
  avg_call_duration_assumed_minutes: number;
}

export interface DailyVolumePoint {
  date: string;
  scheduled: number;
  reminders_sent: number;
  confirmed: number;
  callbacks: number;
}

export interface ResponseDistribution {
  type: string;
  count: number;
}

export interface DashboardMetrics {
  operational: OperationalMetrics;
  business: BusinessMetrics;
  daily_volume: DailyVolumePoint[];
  response_breakdown: ResponseDistribution[];
}

export interface SchedulerRunSummary {
  timestamp: string;
  target_date: string;
  scanned_followups: number;
  reminders_sent: number;
  skipped_opt_out: number;
  skipped_no_consent: number;
  skipped_already_sent: number;
  details: string[];
}
