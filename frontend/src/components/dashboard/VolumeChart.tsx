import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { DailyVolumePoint, ResponseDistribution } from '../../types';

interface VolumeChartProps {
  dailyVolume: DailyVolumePoint[];
  responseBreakdown: ResponseDistribution[];
}

const COLORS = ['#10b981', '#f59e0b', '#a855f7', '#3b82f6', '#ef4444', '#64748b'];

export const VolumeChart: React.FC<VolumeChartProps> = ({ dailyVolume, responseBreakdown }) => {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* 7-Day Activity Trend */}
      <div className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h4 className="text-base font-bold text-slate-900">7-Day Automation Volume</h4>
            <p className="text-xs text-slate-500">
              Prescribed follow-up dates vs. automated reminders sent vs. confirmed visits
            </p>
          </div>
        </div>

        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={dailyVolume} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderRadius: '12px',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                  border: '1px solid #e2e8f0',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
              <Bar dataKey="scheduled" name="Scheduled Dates" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
              <Bar dataKey="reminders_sent" name="Reminders Sent" fill="#0271c7" radius={[4, 4, 0, 0]} />
              <Bar dataKey="confirmed" name="Confirmed Visits" fill="#10b981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="callbacks" name="Callbacks" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Response Breakdown Pie */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs flex flex-col justify-between">
        <div>
          <h4 className="text-base font-bold text-slate-900">Patient Response Types</h4>
          <p className="text-xs text-slate-500 mb-4">Distribution of patient replies</p>
          
          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={responseBreakdown}
                  dataKey="count"
                  nameKey="type"
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={65}
                  paddingAngle={4}
                >
                  {responseBreakdown.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#ffffff',
                    borderRadius: '12px',
                    border: '1px solid #e2e8f0',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="space-y-1.5 pt-2 border-t border-slate-100">
          {responseBreakdown.map((item, idx) => (
            <div key={idx} className="flex items-center justify-between text-xs">
              <div className="flex items-center space-x-2">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                ></span>
                <span className="text-slate-600 truncate">{item.type}</span>
              </div>
              <span className="font-bold text-slate-900">{item.count}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
