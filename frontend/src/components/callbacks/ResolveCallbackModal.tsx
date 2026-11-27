import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';
import { CallbackTask } from '../../types';

interface ResolveCallbackModalProps {
  isOpen: boolean;
  task: CallbackTask;
  onClose: () => void;
  onSuccess: () => void;
}

export const ResolveCallbackModal: React.FC<ResolveCallbackModalProps> = ({
  isOpen,
  task,
  onClose,
  onSuccess,
}) => {
  const currentUser = apiClient.getCurrentUser();
  const [assignedStaff, setAssignedStaff] = useState(task.assigned_staff || currentUser?.full_name || 'Staff Nurse Sarah');
  const [staffNotes, setStaffNotes] = useState(task.staff_notes || '');
  const [outcome, setOutcome] = useState(task.resolution_outcome || 'Patient confirmed new visit date');
  const [newPrescribedDate, setNewPrescribedDate] = useState('');
  const [status, setStatus] = useState<string>('COMPLETED');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isReschedule = outcome === 'Appointment rescheduled with doctor';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (isReschedule && !newPrescribedDate) {
      setError('Please select the new prescribed appointment date for rescheduling.');
      return;
    }

    setIsSubmitting(true);
    try {
      await apiClient.updateCallback(task.id, {
        status,
        assigned_staff: assignedStaff.trim(),
        staff_notes: staffNotes.trim(),
        resolution_outcome: outcome,
        new_prescribed_date: isReschedule ? newPrescribedDate : undefined,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      console.error(err);
      setError(err.response?.data?.detail || 'Failed to update callback ticket');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Resolve Callback Ticket"
      subtitle={`Ticket ${task.id} for ${task.patient_name}`}
      maxWidth="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl">
            {error}
          </div>
        )}

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs space-y-1">
          <div className="font-bold text-amber-900">Reason for Request:</div>
          <div className="text-amber-800">{task.callback_reason}</div>
          <div className="text-amber-700 text-[11px] pt-1">
            Doctor: {task.doctor_name} | Prescribed Date: {task.prescribed_followup_date}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">
              Assigned Staff Member *
            </label>
            <input
              type="text"
              required
              value={assignedStaff}
              onChange={(e) => setAssignedStaff(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">
              Ticket Status *
            </label>
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              <option value="IN_PROGRESS">In Progress (Calling)</option>
              <option value="COMPLETED">Completed (Resolved)</option>
              <option value="CANCELLED">Cancelled</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Resolution Outcome *
          </label>
          <select
            value={outcome}
            onChange={(e) => setOutcome(e.target.value)}
            className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="Appointment rescheduled with doctor">Appointment rescheduled with doctor</option>
            <option value="Patient confirmed new visit date">Patient confirmed original visit date</option>
            <option value="Patient already consulted doctor">Patient already consulted doctor</option>
            <option value="Left voicemail / No answer">Left voicemail / No answer</option>
            <option value="Patient cancelled follow-up">Patient cancelled follow-up</option>
          </select>
        </div>

        {isReschedule && (
          <div className="p-3 bg-brand-50 border border-brand-200 rounded-xl space-y-2 animate-fade-in">
            <label className="block text-xs font-bold text-brand-900">
              New Doctor-Approved Follow-up Date *
            </label>
            <input
              type="date"
              required
              value={newPrescribedDate}
              onChange={(e) => setNewPrescribedDate(e.target.value)}
              className="w-full px-3 py-2 border border-brand-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 bg-white"
            />
            <p className="text-[11px] text-brand-700">
              This will automatically reschedule the event in the system and spawn the linked follow-up.
            </p>
          </div>
        )}

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Staff Call Notes *
          </label>
          <textarea
            required
            rows={3}
            value={staffNotes}
            onChange={(e) => setStaffNotes(e.target.value)}
            placeholder="Document phone call outcome, patient response, and next steps..."
            className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div className="flex items-center justify-end space-x-3 pt-3 border-t border-slate-100">
          <Button variant="outline" size="sm" type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" size="sm" type="submit" isLoading={isSubmitting}>
            Save Call Outcome
          </Button>
        </div>
      </form>
    </Modal>
  );
};
