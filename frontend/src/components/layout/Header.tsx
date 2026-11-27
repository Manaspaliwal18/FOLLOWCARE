import React, { useState } from 'react';
import { Play, Activity, Building2, User, LogOut } from 'lucide-react';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';
import { SchedulerRunSummary } from '../../types';

interface HeaderProps {
  onSchedulerTriggered: () => void;
  currentUser?: any;
}

export const Header: React.FC<HeaderProps> = ({ onSchedulerTriggered, currentUser }) => {
  const [isRunning, setIsRunning] = useState(false);
  const [lastSummary, setLastSummary] = useState<SchedulerRunSummary | null>(null);
  const [showSummaryModal, setShowSummaryModal] = useState(false);

  const handleRunScheduler = async () => {
    setIsRunning(true);
    try {
      const summary = await apiClient.runSchedulerNow();
      setLastSummary(summary);
      setShowSummaryModal(true);
      onSchedulerTriggered();
    } catch (err) {
      console.error('Failed to trigger scheduler:', err);
      alert('Could not trigger scheduler. Please verify the backend is running.');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <>
      <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-20">
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 text-slate-700 bg-slate-50 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-medium">
            <Building2 className="w-4 h-4 text-brand-600" />
            <span>Alokik Hospital — Main Campus</span>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <Button
            variant="primary"
            size="sm"
            onClick={handleRunScheduler}
            isLoading={isRunning}
            className="flex items-center space-x-2 shadow-sm font-semibold bg-emerald-600 hover:bg-emerald-700"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>Run Scheduler Now</span>
          </Button>

          {currentUser && (
            <div className="flex items-center space-x-3 pl-3 border-l border-slate-200">
              <div className="text-right">
                <div className="text-xs font-bold text-slate-800">{currentUser.full_name}</div>
                <div className="text-[10px] uppercase font-semibold text-brand-600 tracking-wider">
                  {currentUser.role}
                </div>
              </div>
              <button
                onClick={() => apiClient.logout()}
                className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 transition-colors"
                title="Log Out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </header>

      {/* Scheduler Result Notification Modal */}
      {showSummaryModal && lastSummary && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-100 max-w-md w-full p-6 animate-fade-in">
            <div className="flex items-center space-x-3 text-emerald-600 mb-3">
              <div className="w-10 h-10 rounded-full bg-emerald-50 flex items-center justify-center">
                <Activity className="w-5 h-5 text-emerald-600" />
              </div>
              <div>
                <h4 className="text-base font-bold text-slate-900">Scheduler Run Complete</h4>
                <p className="text-xs text-slate-500">Evaluation Date: {lastSummary.target_date}</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 my-4 bg-slate-50 p-4 rounded-xl border border-slate-100 text-sm">
              <div>
                <span className="text-xs text-slate-500">Follow-ups Scanned</span>
                <p className="text-lg font-bold text-slate-800">{lastSummary.scanned_followups}</p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Reminders Sent</span>
                <p className="text-lg font-bold text-emerald-600">{lastSummary.reminders_sent}</p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Already Sent (Skipped)</span>
                <p className="text-lg font-bold text-slate-600">{lastSummary.skipped_already_sent}</p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Opted Out (Skipped)</span>
                <p className="text-lg font-bold text-rose-600">{lastSummary.skipped_opt_out}</p>
              </div>
            </div>

            {lastSummary.details.length > 0 && (
              <div className="mb-4">
                <span className="text-xs font-semibold text-slate-600 block mb-1">Execution Log:</span>
                <div className="max-h-36 overflow-y-auto text-xs bg-slate-900 text-slate-200 p-2.5 rounded-lg font-mono space-y-1">
                  {lastSummary.details.map((d, i) => (
                    <div key={i}>{d}</div>
                  ))}
                </div>
              </div>
            )}

            <Button
              variant="secondary"
              className="w-full"
              size="sm"
              onClick={() => setShowSummaryModal(false)}
            >
              Close
            </Button>
          </div>
        </div>
      )}
    </>
  );
};
