import React from 'react';
import {
  Users,
  CalendarCheck,
  Clock,
  Send,
  MessageCircle,
  PhoneCall,
  CheckCircle2,
  TrendingUp,
  Info,
} from 'lucide-react';
import { DashboardMetrics } from '../../types';

interface MetricsGridProps {
  metrics: DashboardMetrics;
}

export const MetricsGrid: React.FC<MetricsGridProps> = ({ metrics }) => {
  const { operational, business } = metrics;

  return (
    <div className="space-y-6">
      {/* Primary Business Impact Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Calls Avoided */}
        <div className="bg-gradient-to-br from-[#347c6e] via-[#22675e] to-[#103b38] text-white rounded-2xl p-5 shadow-[0_16px_34px_rgba(16,59,56,.18)] relative overflow-hidden">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-emerald-100">
              Manual Calls Avoided
            </span>
            <div className="p-2 bg-white/10 rounded-xl">
              <CheckCircle2 className="w-5 h-5 text-white" />
            </div>
          </div>
          <div className="flex items-baseline space-x-2">
            <span className="text-3xl font-extrabold">{business.manual_calls_avoided}</span>
            <span className="text-xs text-emerald-100">calls eliminated</span>
          </div>
          <div className="mt-2 text-[11px] text-emerald-100 flex items-center">
            <Info className="w-3.5 h-3.5 mr-1 shrink-0 opacity-80" />
            <span>Counted when patient self-confirms or verifies visit</span>
          </div>
        </div>

        {/* Estimated Time Saved */}
        <div className="bg-gradient-to-br from-[#5b8d7b] to-[#2c6057] text-white rounded-2xl p-5 shadow-[0_16px_34px_rgba(42,96,87,.16)] relative overflow-hidden">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-brand-100">
              Estimated Time Saved
            </span>
            <div className="p-2 bg-white/10 rounded-xl">
              <Clock className="w-5 h-5 text-white" />
            </div>
          </div>
          <div className="flex items-baseline space-x-2">
            <span className="text-3xl font-extrabold">
              {business.estimated_staff_time_saved_minutes}
            </span>
            <span className="text-xs text-brand-100">minutes</span>
          </div>
          <div className="mt-2 text-[11px] text-brand-100">
            Based on {business.avg_call_duration_assumed_minutes} mins assumed per manual call
          </div>
        </div>

        {/* Response Rate */}
        <div className="bg-white border border-[#e1eae6] rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Patient Response Rate
            </span>
            <div className="p-2 bg-sky-50 text-sky-600 rounded-xl">
              <TrendingUp className="w-5 h-5" />
            </div>
          </div>
          <div className="flex items-baseline space-x-2">
            <span className="text-3xl font-extrabold text-slate-900">
              {business.patient_response_rate_percent}%
            </span>
            <span className="text-xs text-slate-500">of sent reminders</span>
          </div>
          <div className="w-full bg-slate-100 h-1.5 rounded-full mt-3 overflow-hidden">
            <div
              className="bg-sky-500 h-full rounded-full transition-all duration-500"
              style={{ width: `${Math.min(business.patient_response_rate_percent, 100)}%` }}
            ></div>
          </div>
        </div>

        {/* Open Callbacks */}
        <div className="bg-white border border-[#e1eae6] rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Staff Callback Queue
            </span>
            <div className="p-2 bg-amber-50 text-amber-600 rounded-xl">
              <PhoneCall className="w-5 h-5" />
            </div>
          </div>
          <div className="flex items-baseline space-x-2">
            <span className="text-3xl font-extrabold text-amber-600">
              {operational.open_callback_requests}
            </span>
            <span className="text-xs text-slate-500">patients waiting</span>
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Patients who explicitly requested human staff assistance
          </p>
        </div>
      </div>

      {/* Operational Metrics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {/* Due Today */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
          <div className="flex items-center space-x-2 text-slate-500 text-xs font-medium mb-1">
            <CalendarCheck className="w-4 h-4 text-brand-600" />
            <span>Follow-ups Due Today</span>
          </div>
          <p className="text-2xl font-bold text-slate-900">{operational.followups_due_today}</p>
        </div>

        {/* Reminders Sent */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
          <div className="flex items-center space-x-2 text-slate-500 text-xs font-medium mb-1">
            <Send className="w-4 h-4 text-emerald-600" />
            <span>Reminders Dispatched</span>
          </div>
          <p className="text-2xl font-bold text-slate-900">{operational.reminders_sent}</p>
        </div>

        {/* Pending Responses */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
          <div className="flex items-center space-x-2 text-slate-500 text-xs font-medium mb-1">
            <MessageCircle className="w-4 h-4 text-sky-600" />
            <span>Pending Patient Reply</span>
          </div>
          <p className="text-2xl font-bold text-slate-900">{operational.pending_responses}</p>
        </div>

        {/* Total Patients */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
          <div className="flex items-center space-x-2 text-slate-500 text-xs font-medium mb-1">
            <Users className="w-4 h-4 text-slate-600" />
            <span>Total Registered Patients</span>
          </div>
          <p className="text-2xl font-bold text-slate-900">{operational.total_registered_patients}</p>
        </div>
      </div>
    </div>
  );
};
