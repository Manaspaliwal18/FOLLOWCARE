import axios from 'axios';
import {
  Patient,
  FollowUp,
  CallbackTask,
  MessageLog,
  DashboardMetrics,
  SchedulerRunSummary,
  ReminderRulesConfig,
} from '../types';

const API_BASE = 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach Authorization Token to Every Request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('followcare_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle 401 Unauthorized
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('followcare_token');
      localStorage.removeItem('followcare_user');
      window.dispatchEvent(new Event('followcare_auth_change'));
    }
    return Promise.reject(error);
  }
);

export const apiClient = {
  // Authentication
  login: async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    localStorage.setItem('followcare_token', res.data.access_token);
    localStorage.setItem('followcare_user', JSON.stringify(res.data));
    window.dispatchEvent(new Event('followcare_auth_change'));
    return res.data;
  },
  logout: () => {
    localStorage.removeItem('followcare_token');
    localStorage.removeItem('followcare_user');
    window.dispatchEvent(new Event('followcare_auth_change'));
  },
  changePassword: async (currentPassword: string, newPassword: string) => {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },
  getCurrentUser: () => {
    const userStr = localStorage.getItem('followcare_user');
    try {
      return userStr ? JSON.parse(userStr) : null;
    } catch {
      return null;
    }
  },

  // Dashboard
  getDashboardMetrics: async (department?: string): Promise<DashboardMetrics> => {
    const res = await api.get('/dashboard/metrics', { params: { department } });
    return res.data;
  },

  // Patients
  getPatients: async (search?: string, department?: string): Promise<Patient[]> => {
    const res = await api.get('/patients', { params: { search, department } });
    return res.data;
  },
  createPatient: async (payload: {
    full_name: string;
    phone_number: string;
    doctor_name: string;
    department: string;
    hospital_branch?: string;
    communication_consent: boolean;
  }): Promise<Patient> => {
    const res = await api.post('/patients', payload);
    return res.data;
  },
  updatePatient: async (patientId: string, payload: {
    full_name?: string;
    phone_number?: string;
    doctor_name?: string;
    department?: string;
    hospital_branch?: string;
  }): Promise<Patient> => {
    const res = await api.put(`/patients/${patientId}`, payload);
    return res.data;
  },
  updateConsent: async (patientId: string, consentStatus: 'GRANTED' | 'REVOKED', reason: string = 'Staff update') => {
    const res = await api.patch(`/patients/${patientId}/consent`, {
      consent_status: consentStatus,
      reason,
      channel: 'WHATSAPP'
    });
    return res.data;
  },

  // Follow-ups
  getFollowUps: async (params?: {
    status?: string;
    department?: string;
    from_date?: string;
    to_date?: string;
  }): Promise<FollowUp[]> => {
    const res = await api.get('/follow-ups', { params });
    return res.data;
  },
  createFollowUp: async (payload: {
    patient_id: string;
    doctor_name: string;
    department: string;
    prescribed_followup_date: string;
    internal_notes?: string;
  }): Promise<FollowUp> => {
    const res = await api.post('/follow-ups', payload);
    return res.data;
  },
  updateFollowUp: async (id: string, payload: Partial<FollowUp>): Promise<FollowUp> => {
    const res = await api.patch(`/follow-ups/${id}`, payload);
    return res.data;
  },
  rescheduleFollowUp: async (id: string, newDate: string, reason?: string): Promise<FollowUp> => {
    const res = await api.post(`/follow-ups/${id}/reschedule`, {
      new_prescribed_date: newDate,
      reason,
    });
    return res.data;
  },
  checkInFollowUp: async (id: string): Promise<FollowUp> => {
    const res = await api.post(`/follow-ups/${id}/check-in`);
    return res.data;
  },
  markNoShowFollowUp: async (id: string, reason?: string): Promise<FollowUp> => {
    const res = await api.post(`/follow-ups/${id}/no-show`, { reason });
    return res.data;
  },

  // Scheduler
  runSchedulerNow: async (targetDate?: string): Promise<SchedulerRunSummary> => {
    const res = await api.post('/scheduler/run-now', null, {
      params: { target_date: targetDate },
    });
    return res.data;
  },
  getSchedulerConfig: async (): Promise<ReminderRulesConfig> => {
    const res = await api.get('/scheduler/config');
    return res.data;
  },
  updateSchedulerConfig: async (config: {
    remind_on_due_date: boolean;
    remind_one_day_before: boolean;
    interval_hours: number;
    active: boolean;
    avg_call_minutes: number;
  }): Promise<ReminderRulesConfig> => {
    const res = await api.put('/scheduler/config', config);
    return res.data;
  },

  // Callbacks
  getCallbacks: async (status?: string): Promise<CallbackTask[]> => {
    const res = await api.get('/callbacks', { params: { status } });
    return res.data;
  },
  updateCallback: async (
    id: string,
    payload: {
      status?: string;
      assigned_staff?: string;
      staff_notes?: string;
      resolution_outcome?: string;
      new_prescribed_date?: string;
    }
  ): Promise<CallbackTask> => {
    const res = await api.patch(`/callbacks/${id}`, payload);
    return res.data;
  },

  // WhatsApp Simulator
  getSimulatorMessages: async (followUpId?: string): Promise<MessageLog[]> => {
    const res = await api.get('/simulator/messages', {
      params: { follow_up_id: followUpId },
    });
    return res.data;
  },
  sendManualReminder: async (followUpId: string): Promise<MessageLog> => {
    const res = await api.post('/simulator/send-manual', null, {
      params: { follow_up_id: followUpId },
    });
    return res.data;
  },
  sendSimulatedResponse: async (payload: {
    follow_up_id: string;
    action_text: string;
    message_log_id?: string;
  }) => {
    const res = await api.post('/simulator/patient-response', payload);
    return res.data;
  },
  toggleMessageDeliveryStatus: async (
    messageId: string,
    status: 'DELIVERED' | 'FAILED'
  ) => {
    const res = await api.patch(`/simulator/messages/${messageId}/status`, {
      delivery_status: status,
      error_detail: status === 'FAILED' ? 'Simulated SMS/WhatsApp carrier failure' : null,
    });
    return res.data;
  },
  getOutboxMessages: async (limit: number = 50): Promise<MessageLog[]> => {
    const res = await api.get('/simulator/outbox', { params: { limit } });
    return res.data;
  },
  flushOutbox: async (force: boolean = false) => {
    const res = await api.post('/simulator/outbox/flush', null, { params: { force } });
    return res.data;
  },

  // System & Backups
  getSystemStatus: async () => {
    const res = await api.get('/system/status');
    return res.data;
  },
  createBackup: async () => {
    const res = await api.post('/system/backup');
    return res.data;
  },
  listBackups: async () => {
    const res = await api.get('/system/backups');
    return res.data;
  },
  restoreBackup: async (filename: string) => {
    const res = await api.post('/system/restore', { filename });
    return res.data;
  },
};
