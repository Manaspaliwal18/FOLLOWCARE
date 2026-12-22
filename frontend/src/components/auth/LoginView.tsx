import React, { useState } from 'react';
import { Lock, Mail, ShieldAlert, ArrowRight, Activity } from 'lucide-react';
import { Button } from '../common/Button';
import { apiClient } from '../../api/client';

interface LoginViewProps {
  onLoginSuccess: () => void;
}

export const LoginView: React.FC<LoginViewProps> = ({ onLoginSuccess }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);
    try {
      await apiClient.login(email.trim(), password);
      onLoginSuccess();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0d3432] flex items-center justify-center p-4 sm:p-8 relative overflow-hidden">
      <div className="absolute inset-0 opacity-30" style={{ backgroundImage: 'radial-gradient(circle at 15% 15%, #3c806c 0, transparent 30%), radial-gradient(circle at 85% 80%, #669580 0, transparent 28%)' }} />
      <div className="relative max-w-md w-full bg-white rounded-[28px] shadow-[0_32px_100px_rgba(0,0,0,.3)] p-7 sm:p-9 border border-white/70">
        <div className="flex items-center space-x-3 mb-6">
          <div className="w-[58px] h-[58px] rounded-2xl bg-[#f1f7f3] flex items-center justify-center"><img src="/alokik-hospital-logo.png" alt="Alokik Hospital" className="w-12 h-12 object-contain" /></div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Alokik Hospital</h1>
            <p className="text-xs text-brand-700 font-semibold">FollowCare Patient Follow-up</p>
          </div>
        </div>
        <p className="text-xs leading-5 text-slate-500 mb-6">S. N. Complex, Airport Road, Transport Nagar, Udaipur, Rajasthan<br />+91 98295 99888 · alokikhospital99@gmail.com</p>

        <div className="mb-6">
          <div className="flex items-center gap-2"><Activity className="w-4 h-4 text-brand-600"/><h2 className="text-lg font-bold text-slate-800">Hospital Staff Portal</h2></div>
          <p className="text-xs text-slate-500 mt-0.5">Please sign in with your authorized hospital credentials</p>
        </div>

        {error && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center space-x-2 mb-4 animate-fade-in">
            <ShieldAlert className="w-4 h-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Hospital Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="staff@hospital.com"
                className="w-full pl-9 pr-3 py-3 bg-[#f7faf8] border border-[#dce7e2] rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-9 pr-3 py-3 bg-[#f7faf8] border border-[#dce7e2] rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
          </div>

          <Button
            variant="primary"
            type="submit"
            size="lg"
            isLoading={isLoading}
            className="w-full py-2.5 mt-2 flex items-center justify-center space-x-2 font-bold"
          >
            <span>Secure Hospital Sign In</span>
            <ArrowRight className="w-4 h-4" />
          </Button>
        </form>

      </div>
    </div>
  );
};
