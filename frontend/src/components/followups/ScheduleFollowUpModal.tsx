import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';
import { Patient } from '../../types';

interface ScheduleFollowUpModalProps {
  isOpen: boolean;
  patient: Patient;
  onClose: () => void;
  onSuccess: () => void;
}

export const ScheduleFollowUpModal: React.FC<ScheduleFollowUpModalProps> = ({
  isOpen,
  patient,
  onClose,
  onSuccess,
}) => {
  const [doctorName, setDoctorName] = useState(patient.doctor_name);
  const [department, setDepartment] = useState(patient.department);
  const [prescribedDate, setPrescribedDate] = useState('');
  const [internalNotes, setInternalNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!prescribedDate) {
      setError('Please select the prescribed follow-up date.');
      return;
    }

    setIsSubmitting(true);
    try {
      await apiClient.createFollowUp({
        patient_id: patient.id,
        doctor_name: doctorName.trim(),
        department,
        prescribed_followup_date: prescribedDate,
        internal_notes: internalNotes.trim() || undefined,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      console.error(err);
      setError(err.response?.data?.detail || 'Failed to schedule follow-up.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleQuickOffset = (days: number) => {
    const d = new Date();
    d.setDate(d.getDate() + days);
    const localDate = [
      d.getFullYear(),
      String(d.getMonth() + 1).padStart(2, '0'),
      String(d.getDate()).padStart(2, '0'),
    ].join('-');
    setPrescribedDate(localDate);
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Prescribe Follow-up Date"
      subtitle={`Creating follow-up event for ${patient.full_name} (${patient.id})`}
      maxWidth="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl">
            {error}
          </div>
        )}

        <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs space-y-1">
          <div className="text-slate-500">Patient Details:</div>
          <div className="font-bold text-slate-800">{patient.full_name} ({patient.phone_number})</div>
          <div className="text-slate-500">{patient.hospital_branch}</div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Doctor Name *</label>
            <input
              type="text"
              required
              value={doctorName}
              onChange={(e) => setDoctorName(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Department *</label>
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              <option value="Cardiology">Cardiology</option>
              <option value="Orthopedics">Orthopedics</option>
              <option value="General Medicine">General Medicine</option>
              <option value="Pediatrics">Pediatrics</option>
              <option value="Dermatology">Dermatology</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Doctor-Prescribed Follow-up Date *
          </label>
          <input
            type="date"
            required
            value={prescribedDate}
            onChange={(e) => setPrescribedDate(e.target.value)}
            className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />

          {/* Quick preset buttons */}
          <div className="flex items-center space-x-2 mt-2">
            <span className="text-[11px] text-slate-400">Presets:</span>
            <button
              type="button"
              onClick={() => handleQuickOffset(0)}
              className="px-2 py-0.5 text-[11px] font-semibold bg-slate-100 hover:bg-slate-200 rounded text-slate-700"
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => handleQuickOffset(1)}
              className="px-2 py-0.5 text-[11px] font-semibold bg-slate-100 hover:bg-slate-200 rounded text-slate-700"
            >
              +1 Day
            </button>
            <button
              type="button"
              onClick={() => handleQuickOffset(7)}
              className="px-2 py-0.5 text-[11px] font-semibold bg-slate-100 hover:bg-slate-200 rounded text-slate-700"
            >
              +7 Days
            </button>
            <button
              type="button"
              onClick={() => handleQuickOffset(15)}
              className="px-2 py-0.5 text-[11px] font-semibold bg-slate-100 hover:bg-slate-200 rounded text-slate-700"
            >
              +15 Days
            </button>
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Internal Staff Notes (Optional)
          </label>
          <textarea
            rows={2}
            value={internalNotes}
            onChange={(e) => setInternalNotes(e.target.value)}
            placeholder="Staff coordination notes..."
            className="w-full px-3 py-2 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div className="flex items-center justify-end space-x-3 pt-3 border-t border-slate-100">
          <Button variant="outline" size="sm" type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" size="sm" type="submit" isLoading={isSubmitting}>
            Schedule Follow-up
          </Button>
        </div>
      </form>
    </Modal>
  );
};
