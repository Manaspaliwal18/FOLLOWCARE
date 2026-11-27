import React, { useState, useEffect } from 'react';
import { Save, Check, ShieldCheck, Sliders, Clock, AlertCircle } from 'lucide-react';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';

export const SettingsView: React.FC = () => {
  const [remindDueDate, setRemindDueDate] = useState(true);
  const [remindDayBefore, setRemindDayBefore] = useState(true);
  const [avgCallMinutes, setAvgCallMinutes] = useState('5.0');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadConfig = async () => {
      try {
        const cfg = await apiClient.getSchedulerConfig();
        if (cfg) {
          setRemindDueDate(cfg.remind_on_due_date);
          setRemindDayBefore(cfg.remind_one_day_before);
        }
      } catch (err) {
        console.error('Failed to load scheduler config:', err);
      } finally {
        setIsLoading(false);
      }
    };
    loadConfig();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      await apiClient.updateSchedulerConfig({
        remind_on_due_date: remindDueDate,
        remind_one_day_before: remindDayBefore,
        interval_hours: 24,
        active: true
      });
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to persist settings to server.');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">System Settings & Rules</h2>
        <p className="text-xs text-slate-500">
          Configure automated reminder trigger policies and metric calculation parameters
        </p>
      </div>

      {savedSuccess && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center space-x-2 animate-fade-in">
          <Check className="w-4 h-4 text-emerald-600" />
          <span>Automation settings persisted to database successfully!</span>
        </div>
      )}

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center space-x-2 animate-fade-in">
          <AlertCircle className="w-4 h-4 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Reminder Rules Card */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
          <div className="flex items-center space-x-2 text-slate-900 font-bold text-sm">
            <Sliders className="w-4 h-4 text-brand-600" />
            <span>Reminder Trigger Timing</span>
          </div>

          <div className="space-y-3 pt-2">
            <label className="flex items-start space-x-3 cursor-pointer p-3 rounded-xl border border-slate-200 hover:bg-slate-50 transition-colors">
              <input
                type="checkbox"
                checked={remindDueDate}
                onChange={(e) => setRemindDueDate(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
              <div>
                <span className="text-xs font-bold text-slate-800 block">
                  Same-Day Reminder (T-0)
                </span>
                <span className="text-[11px] text-slate-500 block mt-0.5">
                  Sends an automated WhatsApp notification on the exact morning of the doctor-prescribed follow-up date.
                </span>
              </div>
            </label>

            <label className="flex items-start space-x-3 cursor-pointer p-3 rounded-xl border border-slate-200 hover:bg-slate-50 transition-colors">
              <input
                type="checkbox"
                checked={remindDayBefore}
                onChange={(e) => setRemindDayBefore(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
              <div>
                <span className="text-xs font-bold text-slate-800 block">
                  Advance Reminder (T-1 Day)
                </span>
                <span className="text-[11px] text-slate-500 block mt-0.5">
                  Sends a preliminary reminder 24 hours prior to give patients time to confirm or request a reschedule.
                </span>
              </div>
            </label>
          </div>
        </div>

        {/* Business Metrics Formula Assumptions */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
          <div className="flex items-center space-x-2 text-slate-900 font-bold text-sm">
            <Clock className="w-4 h-4 text-brand-600" />
            <span>Estimated Staff Time Saved Calculation</span>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">
              Assumed Average Duration of a Manual Receptionist Call (Minutes)
            </label>
            <div className="flex items-center space-x-3">
              <input
                type="number"
                step="0.5"
                min="1"
                max="30"
                value={avgCallMinutes}
                onChange={(e) => setAvgCallMinutes(e.target.value)}
                className="w-32 px-3 py-2 border border-slate-200 rounded-xl text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              <span className="text-xs text-slate-500">minutes / call</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">
              Formula: <code>Estimated Time Saved = Manual Calls Avoided × Assumed Duration</code>.
              Only confirmed patient visits or staff-verified records count as calls avoided.
            </p>
          </div>
        </div>

        {/* Healthcare Data Privacy Card */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="flex items-center space-x-2 text-slate-900 font-bold text-sm">
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
            <span>Patient Privacy & Healthcare Compliance Invariants</span>
          </div>
          <ul className="text-xs text-slate-600 space-y-1.5 list-disc list-inside pt-1">
            <li><b>Zero-PHI Notifications</b>: Reminders strictly omit medical diagnosis, symptoms, or medication names.</li>
            <li><b>Consent Verification</b>: Outgoing reminders automatically verify active patient consent before dispatch.</li>
            <li><b>Instant Unsubscribe</b>: Inbound "STOP" / "बंद करो" replies immediately revoke consent and suppress all future reminders.</li>
            <li><b>Strict Idempotency</b>: SHA-256 composite keys prevent duplicate reminders if the scheduler is run repeatedly.</li>
          </ul>
        </div>

        <div className="flex justify-end">
          <Button
            variant="primary"
            type="submit"
            isLoading={isSaving}
            className="flex items-center space-x-1.5"
          >
            <Save className="w-4 h-4" />
            <span>Save Configuration</span>
          </Button>
        </div>
      </form>
    </div>
  );
};
