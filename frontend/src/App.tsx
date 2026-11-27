import React, { useState, useEffect } from 'react';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { DashboardView } from './components/dashboard/DashboardView';
import { PatientList } from './components/patients/PatientList';
import { FollowUpList } from './components/followups/FollowUpList';
import { CallbackDesk } from './components/callbacks/CallbackDesk';
import { WhatsAppPhoneFrame } from './components/simulator/WhatsAppPhoneFrame';
import { SettingsView } from './components/settings/SettingsView';
import { LoginView } from './components/auth/LoginView';
import { apiClient } from './api/client';

export function App() {
  const [currentUser, setCurrentUser] = useState<any>(apiClient.getCurrentUser());
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);
  const [openCallbacksCount, setOpenCallbacksCount] = useState<number>(0);
  const [simulatorFollowUpId, setSimulatorFollowUpId] = useState<string | undefined>(undefined);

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

  const handleOpenSimulatorForFollowUp = (followUpId: string) => {
    setSimulatorFollowUpId(followUpId);
    setCurrentTab('simulator');
  };

  // If not authenticated, present secure clinical login screen
  if (!currentUser) {
    return (
      <LoginView
        onLoginSuccess={() => {
          setCurrentUser(apiClient.getCurrentUser());
          triggerGlobalRefresh();
        }}
      />
    );
  }

  return (
    <div className="flex min-h-screen bg-[#F8FAFC]">
      {/* Navigation Sidebar */}
      <Sidebar
        currentTab={currentTab}
        onTabChange={(tab) => {
          setCurrentTab(tab);
          if (tab !== 'simulator') {
            setSimulatorFollowUpId(undefined);
          }
        }}
        openCallbacksCount={openCallbacksCount}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header onSchedulerTriggered={triggerGlobalRefresh} currentUser={currentUser} />

        <main className="p-6 md:p-8 flex-1 overflow-y-auto">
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

          {currentTab === 'settings' && <SettingsView />}
        </main>
      </div>
    </div>
  );
}

export default App;
