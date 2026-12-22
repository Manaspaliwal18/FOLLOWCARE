import React, { useState, useEffect } from 'react';
import { Send, CheckCircle2, MessageSquare, AlertCircle } from 'lucide-react';
import { Badge } from '../common/Badge';
import { apiClient } from '../../api/client';
import { FollowUp } from '../../types';

interface FollowUpListProps {
  onRefreshStats: () => void;
  onOpenSimulatorForFollowUp: (followUpId: string) => void;
}

export const FollowUpList: React.FC<FollowUpListProps> = ({
  onRefreshStats,
  onOpenSimulatorForFollowUp,
}) => {
  const [followups, setFollowups] = useState<FollowUp[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [department, setDepartment] = useState('');
  const [dateFilter, setDateFilter] = useState<'all' | 'today' | 'upcoming'>('all');
  const [isLoading, setIsLoading] = useState(true);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const fetchFollowUps = async () => {
    setIsLoading(true);
    try {
      const todayStr = new Date().toISOString().split('T')[0];
      const params: any = {};
      if (statusFilter) params.status = statusFilter;
      if (department) params.department = department;

      if (dateFilter === 'today') {
        params.from_date = todayStr;
        params.to_date = todayStr;
      } else if (dateFilter === 'upcoming') {
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        params.from_date = tomorrow.toISOString().split('T')[0];
      }

      const data = await apiClient.getFollowUps(params);
      setFollowups(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchFollowUps();
  }, [statusFilter, department, dateFilter]);

  const handleManualReminder = async (followUp: FollowUp) => {
    try {
      await apiClient.sendManualReminder(followUp.id);
      setActionMessage(`Simulated reminder dispatched to ${followUp.patient_name}`);
      setTimeout(() => setActionMessage(null), 4000);
      fetchFollowUps();
      onRefreshStats();
    } catch (err: any) {
      console.error(err);
      alert(err.response?.data?.detail || 'Failed to dispatch manual reminder');
    }
  };

  const handleCheckIn = async (followUp: FollowUp) => {
    try {
      await apiClient.checkInFollowUp(followUp.id);
      setActionMessage(`Patient ${followUp.patient_name} marked as CHECKED-IN at reception.`);
      setTimeout(() => setActionMessage(null), 4000);
      fetchFollowUps();
      onRefreshStats();
    } catch (err: any) {
      console.error(err);
      alert(err.response?.data?.detail || 'Failed to check in patient');
    }
  };

  const handleMarkNoShow = async (followUp: FollowUp) => {
    if (!window.confirm(`Mark ${followUp.patient_name} as NO-SHOW for this follow-up?`)) return;
    try {
      await apiClient.markNoShowFollowUp(followUp.id, 'Patient did not arrive');
      setActionMessage(`Patient ${followUp.patient_name} recorded as NO-SHOW.`);
      setTimeout(() => setActionMessage(null), 4000);
      fetchFollowUps();
      onRefreshStats();
    } catch (err: any) {
      console.error(err);
      alert(err.response?.data?.detail || 'Failed to mark no-show');
    }
  };

  return (
    <div className="space-y-4">
      {/* Toast Alert */}
      {actionMessage && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center justify-between animate-fade-in">
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} className="font-bold ml-2">
            &times;
          </button>
        </div>
      )}

      {/* Filter Toolbar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white p-4 rounded-2xl border border-slate-200">
        <div className="flex flex-wrap items-center gap-2">
          {/* Date Segmented Controls */}
          <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
            <button
              onClick={() => setDateFilter('all')}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                dateFilter === 'all' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              All Dates
            </button>
            <button
              onClick={() => setDateFilter('today')}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                dateFilter === 'today' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              Due Today
            </button>
            <button
              onClick={() => setDateFilter('upcoming')}
              className={`px-3 py-1.5 rounded-lg transition-all ${
                dateFilter === 'upcoming' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              Upcoming
            </button>
          </div>

          {/* Status Dropdown */}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 py-2 px-3 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">Pending Reminder</option>
            <option value="REMINDER_SENT">Reminder Sent</option>
            <option value="CONFIRMED">Confirmed Visit</option>
            <option value="CHECKED_IN">Checked-In (Attended)</option>
            <option value="NO_SHOW">No-Show</option>
            <option value="CALLBACK_REQUESTED">Callback Requested</option>
            <option value="RESCHEDULE_REQUESTED">Reschedule Requested</option>
            <option value="RESCHEDULED">Rescheduled</option>
            <option value="COMPLETED">Completed</option>
          </select>

          {/* Department Filter */}
          <select
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 py-2 px-3 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="">All Departments</option>
            <option value="Cardiology">Cardiology</option>
            <option value="Orthopedics">Orthopedics</option>
            <option value="General Medicine">General Medicine</option>
            <option value="Pediatrics">Pediatrics</option>
            <option value="Dermatology">Dermatology</option>
          </select>
        </div>

        <div className="text-xs text-slate-500 font-medium">
          Showing <span className="font-bold text-slate-900">{followups.length}</span> records
        </div>
      </div>

      {/* Follow-up Queue Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50/80 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Event ID</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Doctor & Dept</th>
                <th className="py-3 px-4">Prescribed Date</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Call Avoided?</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Loading follow-up queue...
                  </td>
                </tr>
              ) : followups.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No follow-up events match the selected criteria.
                  </td>
                </tr>
              ) : (
                followups.map((flw) => {
                  return (
                    <tr key={flw.id} className="hover:bg-slate-50/60 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-slate-700">{flw.id}</td>
                      <td className="py-3 px-4">
                        <div className="font-bold text-slate-900">{flw.patient_name}</div>
                        <div className="text-[11px] text-slate-400">{flw.patient_phone}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-800">{flw.doctor_name}</div>
                        <div className="text-[11px] text-slate-400">{flw.department}</div>
                      </td>
                      <td className="py-3 px-4 font-semibold text-slate-800">
                        {flw.prescribed_followup_date}
                      </td>
                      <td className="py-3 px-4">
                        <Badge status={flw.status} size="sm" />
                      </td>
                      <td className="py-3 px-4">
                        {flw.manual_call_avoided ? (
                          <span className="inline-flex items-center text-emerald-600 font-bold text-xs">
                            <CheckCircle2 className="w-4 h-4 mr-1 text-emerald-500" />
                            Yes
                          </span>
                        ) : (
                          <span className="text-slate-400 text-xs">No</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                        {flw.status === 'PENDING' && (
                          <button
                            onClick={() => handleManualReminder(flw)}
                            className="inline-flex items-center space-x-1 px-2 py-1 text-xs font-semibold text-emerald-700 bg-emerald-50 hover:bg-emerald-100 rounded-lg transition-colors"
                            title="Dispatch Reminder Now"
                          >
                            <Send className="w-3.5 h-3.5" />
                            <span>Remind</span>
                          </button>
                        )}
                        {flw.status !== 'CHECKED_IN' && flw.status !== 'CANCELLED' && flw.status !== 'RESCHEDULED' && (
                          <button
                            onClick={() => handleCheckIn(flw)}
                            className="inline-flex items-center space-x-1 px-2 py-1 text-xs font-semibold text-teal-700 bg-teal-50 hover:bg-teal-100 rounded-lg transition-colors"
                            title="Patient arrived at reception"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>Check-In</span>
                          </button>
                        )}
                        {flw.status !== 'CHECKED_IN' && flw.status !== 'NO_SHOW' && flw.status !== 'CANCELLED' && flw.status !== 'RESCHEDULED' && (
                          <button
                            onClick={() => handleMarkNoShow(flw)}
                            className="inline-flex items-center space-x-1 px-2 py-1 text-xs font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-lg transition-colors"
                            title="Mark patient as No-Show"
                          >
                            <span>No-Show</span>
                          </button>
                        )}
                        <button
                          onClick={() => onOpenSimulatorForFollowUp(flw.id)}
                          className="inline-flex items-center space-x-1 px-2 py-1 text-xs font-semibold text-sky-700 bg-sky-50 hover:bg-sky-100 rounded-lg transition-colors"
                          title="Open in WhatsApp Simulator"
                        >
                          <MessageSquare className="w-3.5 h-3.5" />
                          <span>Simulate</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
