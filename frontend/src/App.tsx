import React, { useState, useEffect } from 'react';
import { Menu } from 'lucide-react';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { DashboardView } from './components/dashboard/DashboardView';
import { PatientList } from './components/patients/PatientList';
import { FollowUpList } from './components/followups/FollowUpList';
import { CallbackDesk } from './components/callbacks/CallbackDesk';
import { WhatsAppPhoneFrame } from './components/simulator/WhatsAppPhoneFrame';
import { SettingsView } from './components/settings/SettingsView';
import { LoginView } from './components/auth/LoginView';
import { LandingPage } from './components/landing/LandingPage';
import { apiClient } from './api/client';

export function App() {
  const [path, setPath] = useState(() => window.location.pathname.replace(/\/$/, '') || '/');
  const navigate = (next: string) => {
    if (window.location.pathname !== next) window.history.pushState({}, '', next);
    setPath(next);
    window.scrollTo(0, 0);
  };
  const [currentUser, setCurrentUser] = useState<any>(apiClient.getCurrentUser());
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);
  const [openCallbacksCount, setOpenCallbacksCount] = useState<number>(0);
  const [simulatorFollowUpId, setSimulatorFollowUpId] = useState<string | undefined>(undefined);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    const handleHistory = () => setPath(window.location.pathname.replace(/\/$/, '') || '/');
    window.addEventListener('popstate', handleHistory);
    return () => window.removeEventListener('popstate', handleHistory);
  }, []);

  useEffect(() => {
    const handleAuthChange = () => {
      setCurrentUser(apiClient.getCurrentUser());
    };
    window.addEventListener('followcare_auth_change', handleAuthChange);
    return () => window.removeEventListener('followcare_auth_change', handleAuthChange);
  }, []);

  const triggerGlobalRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  const fetchOpenCallbacksCount = async () => {
    if (!currentUser) return;
    try {
      const callbacks = await apiClient.getCallbacks('OPEN');
      setOpenCallbacksCount(callbacks.length);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchOpenCallbacksCount();
  }, [refreshTrigger, currentUser]);

  useEffect(() => {
    if (path === '/dashboard' && !currentUser) {
      window.history.replaceState({}, '', '/login');
      setPath('/login');
    } else if (path === '/login' && currentUser) {
      window.history.replaceState({}, '', '/dashboard');
      setPath('/dashboard');
    }
  }, [path, currentUser]);

  const handleOpenSimulatorForFollowUp = (followUpId: string) => {
    setSimulatorFollowUpId(followUpId);
    setCurrentTab('simulator');
  };

  const pageHeading: Record<string, { title: string; subtitle: string }> = {
    patients: { title: 'Patient Directory', subtitle: 'Manage patient records, communication consent, and prescribed follow-ups.' },
    followups: { title: 'Follow-up Schedule', subtitle: 'Track upcoming visits, reminders, and patient responses.' },
    callbacks: { title: 'Callback Desk', subtitle: 'Coordinate personal outreach for patients requesting staff assistance.' },
    simulator: { title: 'WhatsApp Reminder Preview', subtitle: 'Review and simulate the patient reminder conversation flow.' },
    settings: { title: 'Hospital Settings', subtitle: 'Manage reminder timing, system maintenance, and account security.' },
  };

  if (path === '/') {
    return <LandingPage
      onOpenDashboard={() => navigate(currentUser ? '/dashboard' : '/login')}
      onStaffLogin={() => navigate(currentUser ? '/dashboard' : '/login')}
    />;
  }

  if (path !== '/login' && path !== '/dashboard') {
    return <LandingPage onOpenDashboard={() => navigate(currentUser ? '/dashboard' : '/login')}
      onStaffLogin={() => navigate(currentUser ? '/dashboard' : '/login')} />;
  }

  if (!currentUser) {
    return (
      <LoginView
        onLoginSuccess={() => {
          setCurrentUser(apiClient.getCurrentUser());
          triggerGlobalRefresh();
          navigate('/dashboard');
        }}
      />
    );
  }

  return (
    <div className="app-shell flex min-h-screen">
      {/* Navigation Sidebar */}
      <Sidebar
        currentTab={currentTab}
        currentUserRole={currentUser.role}
        mobileOpen={mobileNavOpen}
        onClose={() => setMobileNavOpen(false)}
        onTabChange={(tab) => {
          setCurrentTab(tab);
          setMobileNavOpen(false);
          if (tab !== 'simulator') {
            setSimulatorFollowUpId(undefined);
          }
        }}
        openCallbacksCount={openCallbacksCount}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header onSchedulerTriggered={triggerGlobalRefresh} currentUser={currentUser} onMenuClick={() => setMobileNavOpen(true)} />

        <main className="p-6 md:p-8 flex-1 min-w-0 overflow-y-auto">
          <div className="app-content">
          {currentTab !== 'dashboard' && pageHeading[currentTab] && (
            <div className="mb-6">
              <div className="text-[10px] font-bold uppercase tracking-[.17em] text-brand-700 mb-1">Alokik Hospital · FollowCare</div>
              <h1 className="text-2xl md:text-[28px] font-bold text-slate-900 tracking-tight">{pageHeading[currentTab].title}</h1>
              <p className="text-sm text-slate-500 mt-1">{pageHeading[currentTab].subtitle}</p>
            </div>
          )}
          {currentTab === 'dashboard' && (
            <DashboardView
              onNavigateTab={(tab) => setCurrentTab(tab)}
              refreshTrigger={refreshTrigger}
            />
          )}

          {currentTab === 'patients' && (
            <PatientList onRefreshStats={triggerGlobalRefresh} />
          )}

          {currentTab === 'followups' && (
            <FollowUpList
              onRefreshStats={triggerGlobalRefresh}
              onOpenSimulatorForFollowUp={handleOpenSimulatorForFollowUp}
            />
          )}

          {currentTab === 'callbacks' && (
            <CallbackDesk onRefreshStats={triggerGlobalRefresh} />
          )}

          {currentTab === 'simulator' && (
            <WhatsAppPhoneFrame
              initialFollowUpId={simulatorFollowUpId}
              onPatientResponseReceived={triggerGlobalRefresh}
            />
          )}

          {currentTab === 'settings' && <SettingsView isAdmin={currentUser.role === 'ADMIN'} />}
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;
