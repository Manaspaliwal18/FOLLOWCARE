import React, { useState, useEffect } from 'react';
import { Search, Plus, CalendarPlus, CheckCircle, XCircle, Edit2 } from 'lucide-react';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { PatientRegisterModal } from './PatientRegisterModal';
import { PatientEditModal } from './PatientEditModal';
import { ScheduleFollowUpModal } from '../followups/ScheduleFollowUpModal';
import { apiClient } from '../../api/client';
import { Patient } from '../../types';

interface PatientListProps {
  onRefreshStats: () => void;
}

export const PatientList: React.FC<PatientListProps> = ({ onRefreshStats }) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [selectedPatientForEdit, setSelectedPatientForEdit] = useState<Patient | null>(null);
  const [selectedPatientForFollowUp, setSelectedPatientForFollowUp] = useState<Patient | null>(null);

  const fetchPatients = async () => {
    setIsLoading(true);
    try {
      const data = await apiClient.getPatients(search || undefined, department || undefined);
      setPatients(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, [search, department]);

  const handleToggleConsent = async (patient: Patient) => {
    const currentStatus = patient.consents[0]?.consent_status || 'GRANTED';
    const nextStatus = currentStatus === 'GRANTED' ? 'REVOKED' : 'GRANTED';
    try {
      await apiClient.updateConsent(patient.id, nextStatus, 'Receptionist toggled consent status');
      fetchPatients();
      onRefreshStats();
    } catch (err) {
      console.error(err);
      alert('Failed to update communication consent');
    }
  };

  return (
    <div className="space-y-4">
      {/* Search & Actions Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white p-4 rounded-2xl border border-slate-200">
        <div className="flex flex-1 items-center space-x-3">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              placeholder="Search by patient name, phone, or ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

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

        <Button
          variant="primary"
          size="sm"
          onClick={() => setIsRegisterOpen(true)}
          className="flex items-center space-x-1.5"
        >
          <Plus className="w-4 h-4" />
          <span>Register New Patient</span>
        </Button>
      </div>

      {/* Patient Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50/80 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Patient ID</th>
                <th className="py-3 px-4">Full Name</th>
                <th className="py-3 px-4">Mobile (WhatsApp)</th>
                <th className="py-3 px-4">Doctor & Dept</th>
                <th className="py-3 px-4">Consent Status</th>
                <th className="py-3 px-4">Registered Date</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Loading patient records...
                  </td>
                </tr>
              ) : patients.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No patients found matching your search.
                  </td>
                </tr>
              ) : (
                patients.map((p) => {
                  const consent = p.consents[0]?.consent_status || 'GRANTED';
                  return (
                    <tr key={p.id} className="hover:bg-slate-50/60 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-slate-700">{p.id}</td>
                      <td className="py-3 px-4 font-bold text-slate-900">{p.full_name}</td>
                      <td className="py-3 px-4 font-medium text-slate-600">{p.phone_number}</td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-800">{p.doctor_name}</div>
                        <div className="text-[11px] text-slate-400">{p.department}</div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge status={consent} size="sm" />
                      </td>
                      <td className="py-3 px-4 text-slate-500">{p.visit_date}</td>
                      <td className="py-3 px-4 text-right space-x-1.5">
                        <button
                          onClick={() => setSelectedPatientForEdit(p)}
                          className="p-1.5 text-slate-400 hover:text-brand-600 hover:bg-brand-50 rounded-lg transition-colors"
                          title="Edit Patient Details"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => setSelectedPatientForFollowUp(p)}
                          className="inline-flex items-center space-x-1 px-2.5 py-1 text-xs font-semibold text-brand-700 bg-brand-50 hover:bg-brand-100 rounded-lg transition-colors"
                          title="Schedule Prescribed Follow-up"
                        >
                          <CalendarPlus className="w-3.5 h-3.5" />
                          <span>Add Follow-up</span>
                        </button>
                        <button
                          onClick={() => handleToggleConsent(p)}
                          className={`p-1.5 rounded-lg text-xs transition-colors ${
                            consent === 'GRANTED'
                              ? 'text-slate-400 hover:text-rose-600 hover:bg-rose-50'
                              : 'text-emerald-600 hover:bg-emerald-50'
                          }`}
                          title={consent === 'GRANTED' ? 'Revoke Consent' : 'Grant Consent'}
                        >
                          {consent === 'GRANTED' ? (
                            <XCircle className="w-4 h-4" />
                          ) : (
                            <CheckCircle className="w-4 h-4" />
                          )}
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

      {/* Modals */}
      <PatientRegisterModal
        isOpen={isRegisterOpen}
        onClose={() => setIsRegisterOpen(false)}
        onSuccess={() => {
          fetchPatients();
          onRefreshStats();
        }}
      />

      {selectedPatientForEdit && (
        <PatientEditModal
          isOpen={true}
          patient={selectedPatientForEdit}
          onClose={() => setSelectedPatientForEdit(null)}
          onSuccess={() => {
            setSelectedPatientForEdit(null);
            fetchPatients();
            onRefreshStats();
          }}
        />
      )}

      {selectedPatientForFollowUp && (
        <ScheduleFollowUpModal
          isOpen={true}
          patient={selectedPatientForFollowUp}
          onClose={() => setSelectedPatientForFollowUp(null)}
          onSuccess={() => {
            setSelectedPatientForFollowUp(null);
            onRefreshStats();
          }}
        />
      )}
    </div>
  );
};
