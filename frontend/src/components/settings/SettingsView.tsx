import React, { useState, useEffect } from 'react';
import { Save, Check, ShieldCheck, Sliders, Clock, AlertCircle, Database, HardDrive, RefreshCw } from 'lucide-react';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';
import { SystemStatus, BackupRecord } from '../../types';

export const SettingsView: React.FC<{ isAdmin: boolean }> = ({ isAdmin }) => {
  const [remindDueDate, setRemindDueDate] = useState(true);
  const [remindDayBefore, setRemindDayBefore] = useState(true);
  const [schedulerActive, setSchedulerActive] = useState(true);
  const [avgCallMinutes, setAvgCallMinutes] = useState('5.0');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // System & Backups state
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [backups, setBackups] = useState<BackupRecord[]>([]);
  const [isBackingUp, setIsBackingUp] = useState(false);
  const [backupNotice, setBackupNotice] = useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordNotice, setPasswordNotice] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [cfg, statusData, backupList] = await Promise.all([
        apiClient.getSchedulerConfig().catch(() => null),
        apiClient.getSystemStatus().catch(() => null),
        apiClient.listBackups().catch(() => [])
      ]);
      if (cfg) {
        setRemindDueDate(cfg.remind_on_due_date);
        setRemindDayBefore(cfg.remind_one_day_before);
        setSchedulerActive(cfg.active);
        setAvgCallMinutes(String(cfg.avg_call_minutes ?? 5));
      }
      if (statusData) setSystemStatus(statusData);
      if (backupList) setBackups(backupList);
    } catch (err) {
      console.error('Failed to load system settings:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isAdmin) loadData();
    else setIsLoading(false);
  }, [isAdmin]);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPasswordNotice(null);
    if (newPassword.length < 12) {
      setError('Choose a password with at least 12 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('The new password and confirmation do not match.');
      return;
    }
    try {
      await apiClient.changePassword(currentPassword, newPassword);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setPasswordNotice('Password updated. Use the new password next time you sign in.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Password update failed.');
    }
  };

  const handleCreateBackup = async () => {
    setIsBackingUp(true);
    setBackupNotice(null);
    try {
      const res = await apiClient.createBackup();
      setBackupNotice(`Created backup ${res.filename} (${(res.size_bytes / 1024).toFixed(1)} KB) with verified SHA-256 checksum.`);
      loadData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Backup creation failed');
    } finally {
      setIsBackingUp(false);
    }
  };

  const handleRestore = async (filename: string) => {
    if (!window.confirm(`RESTORE WARNING: Overwrite active database with backup "${filename}"?\nA safety pre-restore backup will be created automatically.`)) {
      return;
    }
    try {
      await apiClient.restoreBackup(filename);
      alert('Database restored successfully from backup.');
      loadData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Database restore failed');
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      await apiClient.updateSchedulerConfig({
        remind_on_due_date: remindDueDate,
        remind_one_day_before: remindDayBefore,
        interval_hours: 24,
        active: schedulerActive,
        avg_call_minutes: Number(avgCallMinutes),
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

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center space-x-2 animate-fade-in">
          <AlertCircle className="w-4 h-4 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      <section className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Change your password</h3>
          <p className="text-xs text-slate-500 mt-1">Use at least 12 characters. New installations show one-time credentials in the server console.</p>
        </div>
        {passwordNotice && <p className="text-xs text-emerald-700">{passwordNotice}</p>}
        <form onSubmit={handleChangePassword} className="grid gap-3 sm:grid-cols-2">
          <input type="password" required autoComplete="current-password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} placeholder="Current password" className="px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          <input type="password" required minLength={12} autoComplete="new-password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="New password (12+ characters)" className="px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          <input type="password" required minLength={12} autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Confirm new password" className="px-3 py-2 border border-slate-200 rounded-xl text-sm" />
          <Button type="submit" variant="secondary">Update Password</Button>
        </form>
      </section>

      {isAdmin && <>

      {savedSuccess && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center space-x-2 animate-fade-in">
          <Check className="w-4 h-4 text-emerald-600" />
          <span>Automation settings persisted to database successfully!</span>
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
              <input type="checkbox" checked={schedulerActive} onChange={(e) => setSchedulerActive(e.target.checked)} className="mt-0.5 h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500" />
              <div>
                <span className="text-xs font-bold text-slate-800 block">Automated Reminder Scheduler</span>
                <span className="text-[11px] text-slate-500 block mt-0.5">Pause all scheduled reminders without deleting follow-up records.</span>
              </div>
            </label>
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
            <li><b>Minimal Reminder Content</b>: Simulated reminders omit diagnoses, symptoms, and medication names. Patient names, clinicians, and dates remain sensitive health information.</li>
            <li><b>Consent Verification</b>: Outgoing reminders automatically verify active patient consent before dispatch.</li>
            <li><b>Instant Unsubscribe</b>: Inbound "STOP" / "बंद करो" replies immediately revoke consent and suppress all future reminders.</li>
            <li><b>Strict Idempotency</b>: SHA-256 composite keys prevent duplicate reminders if the scheduler is run repeatedly.</li>
          </ul>
        </div>

        {/* Hospital Deployment & Timezone Info */}
        {systemStatus && (
          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-3">
            <div className="flex items-center justify-between text-slate-900 font-bold text-sm">
              <div className="flex items-center space-x-2">
                <Clock className="w-4 h-4 text-brand-600" />
                <span>Hospital Environment & Send Window</span>
              </div>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                systemStatus.is_send_window_active ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
              }`}>
                {systemStatus.is_send_window_active ? 'Send Window Active' : 'Quiet Hours Active'}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-100">
                <span className="text-slate-400 block text-[10px] font-bold uppercase">Hospital Name</span>
                <span className="font-bold text-slate-800 text-sm">{systemStatus.hospital_name}</span>
              </div>
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-100">
                <span className="text-slate-400 block text-[10px] font-bold uppercase">Configured Timezone</span>
                <span className="font-semibold text-slate-800">{systemStatus.hospital_timezone}</span>
              </div>
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-100">
                <span className="text-slate-400 block text-[10px] font-bold uppercase">Hospital Current Time</span>
                <span className="font-mono text-slate-700">{systemStatus.hospital_current_time}</span>
              </div>
            </div>
            <p className="text-[11px] text-slate-400">
              Quiet hours policy: Outbound patient messages are restricted to <b>09:00 AM – 07:00 PM IST</b> to protect patient privacy and sleep. Off-hours jobs are safely stored in the Outbox queue.
            </p>
          </div>
        )}

        {/* Database Backups & Offline Maintenance */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
          <div className="flex items-center justify-between text-slate-900 font-bold text-sm">
            <div className="flex items-center space-x-2">
              <Database className="w-4 h-4 text-brand-600" />
              <span>Database Backups & Maintenance</span>
            </div>
            <button
              type="button"
              onClick={handleCreateBackup}
              disabled={isBackingUp}
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors disabled:opacity-50"
            >
              <HardDrive className="w-3.5 h-3.5" />
              <span>{isBackingUp ? 'Creating Backup...' : 'Create Instant Backup'}</span>
            </button>
          </div>

          {backupNotice && (
            <div className="p-2.5 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center space-x-2">
              <Check className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>{backupNotice}</span>
            </div>
          )}

          <div className="border border-slate-100 rounded-xl overflow-hidden">
            <div className="bg-slate-50/80 px-4 py-2 border-b border-slate-100 text-[11px] font-bold uppercase tracking-wider text-slate-500 flex justify-between">
              <span>Backup File ({backups.length})</span>
              <span>Size & Action</span>
            </div>
            {backups.length === 0 ? (
              <div className="py-6 text-center text-xs text-slate-400">
                No backups created yet. Click "Create Instant Backup" above.
              </div>
            ) : (
              <div className="divide-y divide-slate-100 max-h-56 overflow-y-auto">
                {backups.map((b) => (
                  <div key={b.filename} className="px-4 py-2.5 text-xs flex items-center justify-between hover:bg-slate-50/60">
                    <div>
                      <span className="font-mono font-bold text-slate-800 block">{b.filename}</span>
                      <span className="text-[10px] text-slate-400">
                        {new Date(b.created_at).toLocaleString()} • SHA-256: {b.sha256.slice(0, 12)}...
                      </span>
                    </div>
                    <div className="flex items-center space-x-3">
                      <span className="text-[11px] text-slate-500 font-semibold">
                        {(b.size_bytes / 1024).toFixed(1)} KB
                      </span>
                      <button
                        type="button"
                        onClick={() => handleRestore(b.filename)}
                        className="px-2 py-1 text-[11px] font-semibold text-brand-700 hover:text-brand-900 bg-brand-50 hover:bg-brand-100 rounded-lg transition-colors"
                      >
                        Restore
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <p className="text-[11px] text-slate-400">
            Backups perform an atomic <code>PRAGMA wal_checkpoint(TRUNCATE)</code> to flush all pending writes to disk, verify SQLite integrity, and compute SHA-256 checksums.
          </p>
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
      </>}
    </div>
  );
};
