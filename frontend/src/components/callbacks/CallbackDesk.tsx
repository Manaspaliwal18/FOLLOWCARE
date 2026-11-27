import React, { useState, useEffect } from 'react';
import { Phone, CheckCircle, Clock, FileText, UserCheck } from 'lucide-react';
import { Badge } from '../common/Badge';
import { Button } from '../common/Button';
import { ResolveCallbackModal } from './ResolveCallbackModal';
import { apiClient } from '../../api/client';
import { CallbackTask } from '../../types';

interface CallbackDeskProps {
  onRefreshStats: () => void;
}

export const CallbackDesk: React.FC<CallbackDeskProps> = ({ onRefreshStats }) => {
  const [tasks, setTasks] = useState<CallbackTask[]>([]);
  const [statusFilter, setStatusFilter] = useState<'OPEN' | 'IN_PROGRESS' | 'COMPLETED' | 'ALL'>('OPEN');
  const [isLoading, setIsLoading] = useState(true);
  const [selectedTaskForResolution, setSelectedTaskForResolution] = useState<CallbackTask | null>(null);

  const fetchTasks = async () => {
    setIsLoading(true);
    try {
      const data = await apiClient.getCallbacks(statusFilter === 'ALL' ? undefined : statusFilter);
      setTasks(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, [statusFilter]);

  const handleClaimTask = async (task: CallbackTask) => {
    try {
      await apiClient.updateCallback(task.id, {
        status: 'IN_PROGRESS',
        assigned_staff: 'Staff Nurse (You)',
      });
      fetchTasks();
      onRefreshStats();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-4">
      {/* Overview & Filter Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-slate-900">Hospital Staff Callback Queue</h3>
          <p className="text-xs text-slate-500">
            Dedicated triage desk for patients who requested human staff calls or rescheduling
          </p>
        </div>

        <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
          <button
            onClick={() => setStatusFilter('OPEN')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              statusFilter === 'OPEN' ? 'bg-white text-amber-700 shadow-xs' : 'text-slate-600'
            }`}
          >
            Open Requests
          </button>
          <button
            onClick={() => setStatusFilter('IN_PROGRESS')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              statusFilter === 'IN_PROGRESS' ? 'bg-white text-blue-700 shadow-xs' : 'text-slate-600'
            }`}
          >
            In Progress
          </button>
          <button
            onClick={() => setStatusFilter('COMPLETED')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              statusFilter === 'COMPLETED' ? 'bg-white text-emerald-700 shadow-xs' : 'text-slate-600'
            }`}
          >
            Resolved
          </button>
          <button
            onClick={() => setStatusFilter('ALL')}
            className={`px-3 py-1.5 rounded-lg transition-all ${
              statusFilter === 'ALL' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
            }`}
          >
            All Tickets
          </button>
        </div>
      </div>

      {/* Task Cards Grid */}
      {isLoading ? (
        <div className="py-12 text-center text-xs text-slate-400">Loading callback tickets...</div>
      ) : tasks.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
          <div className="w-12 h-12 bg-emerald-50 text-emerald-600 rounded-full flex items-center justify-center mx-auto mb-3">
            <CheckCircle className="w-6 h-6" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Queue is Clear!</h4>
          <p className="text-xs text-slate-500 mt-1">
            No callback tickets currently matching the selected filter.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {tasks.map((task) => {
            return (
              <div
                key={task.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between hover:border-slate-300 transition-all"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-mono text-xs font-bold text-slate-600">{task.id}</span>
                    <Badge status={task.status} size="sm" />
                  </div>

                  <div className="mb-3">
                    <h4 className="text-base font-bold text-slate-900">{task.patient_name}</h4>
                    <div className="flex items-center text-xs text-slate-600 mt-0.5">
                      <Phone className="w-3.5 h-3.5 mr-1 text-slate-400" />
                      <span className="font-semibold">{task.patient_phone}</span>
                    </div>
                  </div>

                  <div className="bg-amber-50/70 border border-amber-200/60 rounded-xl p-3 text-xs text-amber-900 mb-3 space-y-1">
                    <div className="font-bold">Reason for Callback:</div>
                    <p className="text-amber-800">{task.callback_reason}</p>
                  </div>

                  <div className="text-[11px] text-slate-500 space-y-0.5 mb-4">
                    <div>Doctor: <span className="font-semibold text-slate-700">{task.doctor_name}</span></div>
                    <div>Prescribed Date: <span className="font-semibold text-slate-700">{task.prescribed_followup_date}</span></div>
                    {task.assigned_staff && (
                      <div className="flex items-center text-brand-700 font-semibold pt-1">
                        <UserCheck className="w-3 h-3 mr-1" />
                        <span>Assigned to: {task.assigned_staff}</span>
                      </div>
                    )}
                  </div>

                  {task.staff_notes && (
                    <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 text-xs text-slate-600 mb-3">
                      <span className="font-semibold text-slate-800 block text-[11px]">Staff Call Notes:</span>
                      {task.staff_notes}
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-slate-100 flex items-center justify-end space-x-2">
                  {task.status === 'OPEN' && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleClaimTask(task)}
                      className="text-xs"
                    >
                      Claim Ticket
                    </Button>
                  )}
                  {task.status !== 'COMPLETED' ? (
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => setSelectedTaskForResolution(task)}
                      className="text-xs"
                    >
                      Resolve Call
                    </Button>
                  ) : (
                    <span className="text-[11px] font-semibold text-emerald-600 flex items-center">
                      <CheckCircle className="w-3.5 h-3.5 mr-1" />
                      Resolved
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {selectedTaskForResolution && (
        <ResolveCallbackModal
          isOpen={true}
          task={selectedTaskForResolution}
          onClose={() => setSelectedTaskForResolution(null)}
          onSuccess={() => {
            setSelectedTaskForResolution(null);
            fetchTasks();
            onRefreshStats();
          }}
        />
      )}
    </div>
  );
};
