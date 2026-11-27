import React, { useState, useEffect } from 'react';
import { RefreshCw, Filter } from 'lucide-react';
import { MetricsGrid } from './MetricsGrid';
import { VolumeChart } from './VolumeChart';
import { apiClient } from '../../api/client';
import { DashboardMetrics } from '../../types';

interface DashboardViewProps {
  onNavigateTab: (tab: string) => void;
  refreshTrigger: number;
}

export const DashboardView: React.FC<DashboardViewProps> = ({ onNavigateTab, refreshTrigger }) => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [department, setDepartment] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const fetchMetrics = async () => {
    setIsLoading(true);
    try {
      const data = await apiClient.getDashboardMetrics(department || undefined);
      setMetrics(data);
    } catch (err) {
      console.error('Failed to load dashboard metrics:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, [department, refreshTrigger]);

  return (
    <div className="space-y-6">
      {/* Page Title & Department Filter */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Follow-up Automation Dashboard
          </h2>
          <p className="text-xs text-slate-500">
            Real-time tracking of automated reminders, patient confirmations, and human callback triage
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="relative">
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="bg-white border border-slate-200 text-xs font-semibold text-slate-700 py-2 pl-3 pr-8 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              <option value="">All Hospital Departments</option>
              <option value="Cardiology">Cardiology</option>
              <option value="Orthopedics">Orthopedics</option>
              <option value="General Medicine">General Medicine</option>
              <option value="Pediatrics">Pediatrics</option>
              <option value="Dermatology">Dermatology</option>
            </select>
          </div>

          <button
            onClick={fetchMetrics}
            className="p-2 bg-white border border-slate-200 rounded-xl text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-colors"
            title="Refresh Metrics"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {metrics && (
        <>
          <MetricsGrid metrics={metrics} />
          <VolumeChart
            dailyVolume={metrics.daily_volume}
            responseBreakdown={metrics.response_breakdown}
          />
        </>
      )}
    </div>
  );
};
