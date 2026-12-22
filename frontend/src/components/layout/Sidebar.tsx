import React from 'react';
import {
  LayoutDashboard,
  Users,
  CalendarClock,
  PhoneCall,
  MessageSquare,
  Settings,
  X,
} from 'lucide-react';

interface SidebarProps {
  currentTab: string;
  onTabChange: (tab: string) => void;
  openCallbacksCount?: number;
  currentUserRole?: string;
  mobileOpen?: boolean;
  onClose?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onTabChange,
  openCallbacksCount = 0,
  currentUserRole,
  mobileOpen = false,
  onClose,
}) => {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'patients', label: 'Patients', icon: Users },
    { id: 'followups', label: 'Follow-ups Queue', icon: CalendarClock },
    {
      id: 'callbacks',
      label: 'Callback Desk',
      icon: PhoneCall,
      badge: openCallbacksCount > 0 ? openCallbacksCount : undefined,
      badgeColor: 'bg-amber-500 text-white',
    },
    { id: 'simulator', label: 'WhatsApp Simulator', icon: MessageSquare },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <>
      <button aria-label="Close navigation" onClick={onClose} className={`fixed inset-0 z-30 bg-[#092c2a]/45 backdrop-blur-sm md:hidden ${mobileOpen ? 'block' : 'hidden'}`} />
    <aside className={`w-64 bg-[#103b38] text-white border-r border-white/10 flex flex-col h-screen sticky top-0 z-40 transition-transform duration-300 md:translate-x-0 ${mobileOpen ? 'translate-x-0' : '-translate-x-full'} fixed left-0 top-0 md:relative md:left-auto md:top-auto`}>
      {/* Brand Logo Header */}
      <div className="h-[76px] flex items-center px-5 border-b border-white/10">
        <div className="flex items-center space-x-2.5">
          <div className="w-12 h-10 flex items-center justify-center">
            <img src="/alokik-hospital-logo.png" alt="Alokik Hospital" className="max-h-10 max-w-12 object-contain" />
          </div>
          <div>
            <span className="text-lg font-bold text-white tracking-tight block leading-none">
              Follow<span className="text-[#a8d1bf]">Care</span>
            </span>
            <span className="text-[10px] uppercase font-semibold tracking-[.16em] text-[#a9c5bc] block mt-1">
              Alokik Hospital
            </span>
          </div>
        </div>
        <button onClick={onClose} className="ml-auto p-2 text-white/70 hover:text-white md:hidden" aria-label="Close menu"><X className="w-5 h-5" /></button>
      </div>

      {/* Navigation Links */}
      <nav className="p-4 pt-6 space-y-1 flex-1 overflow-y-auto">
        <div className="px-3 py-2 text-[10px] font-bold uppercase tracking-[.17em] text-[#86a89c]">
          Core Operations
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onTabChange(item.id)}
              className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                isActive
                  ? 'bg-[#2c6258] text-white font-bold shadow-sm ring-1 ring-white/10'
                  : 'text-[#c0d3cc] hover:bg-white/8 hover:text-white'
              }`}
            >
              <div className="flex items-center space-x-3">
                <Icon
                  className={`w-5 h-5 ${
                    isActive ? 'text-[#b8dfca]' : 'text-[#82a59a] group-hover:text-white'
                  }`}
                />
                <span>{item.label}</span>
              </div>
              {item.badge !== undefined && (
                <span
                  className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                    item.badgeColor || 'bg-white/10 text-white'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="p-4 border-t border-white/10 bg-[#0c302e]/50">
        <div className="p-3 bg-white/5 rounded-xl border border-white/10">
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="font-semibold text-[#e2eee8]">Automation Engine</span>
            <span className="flex items-center text-[#a8d1bf] font-medium text-[11px]">
              <span className="w-2 h-2 rounded-full bg-[#82c4a5] animate-pulse mr-1"></span>
              Active
            </span>
          </div>
          <p className="text-[10px] leading-5 text-[#9db8af]">+91 98295 99888<br />alokikhospital99@gmail.com</p>
        </div>
      </div>
    </aside>
    </>
  );
};
