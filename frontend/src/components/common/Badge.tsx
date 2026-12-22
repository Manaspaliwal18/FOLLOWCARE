import React from 'react';
import { FollowUpStatus } from '../../types';

interface BadgeProps {
  status: FollowUpStatus | string;
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({ status, size = 'sm' }) => {
  const sizeClasses = size === 'sm' ? 'px-2.5 py-0.5 text-xs font-semibold' : 'px-3 py-1 text-sm font-semibold';

  const getStyle = () => {
    switch (status) {
      case 'CONFIRMED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'CHECKED_IN':
        return 'bg-teal-50 text-teal-700 border-teal-200';
      case 'NO_SHOW':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'RESCHEDULED':
        return 'bg-indigo-50 text-indigo-700 border-indigo-200';
      case 'REMINDER_SENT':
        return 'bg-sky-50 text-sky-700 border-sky-200';
      case 'CALLBACK_REQUESTED':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'RESCHEDULE_REQUESTED':
        return 'bg-purple-50 text-purple-700 border-purple-200';
      case 'PENDING_STAFF_VERIFICATION':
        return 'bg-orange-50 text-orange-700 border-orange-200';
      case 'COMPLETED':
        return 'bg-slate-100 text-slate-700 border-slate-300';
      case 'CANCELLED':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'OPEN':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'IN_PROGRESS':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'GRANTED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'REVOKED':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'DELIVERED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'FAILED':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'PENDING':
      default:
        return 'bg-slate-50 text-slate-600 border-slate-200';
    }
  };

  const formatText = (text: string) => {
    return text.replace(/_/g, ' ');
  };

  return (
    <span className={`inline-flex items-center rounded-full border ${getStyle()} ${sizeClasses}`}>
      <span className="w-1.5 h-1.5 rounded-full mr-1.5 bg-current opacity-70"></span>
      {formatText(status)}
    </span>
  );
};
