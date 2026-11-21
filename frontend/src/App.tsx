import React, { useState, useEffect, useCallback } from 'react';
import { ActiveTab, BlockchainStatusResponse } from './types';
import { api, ApiError } from './services/api';
import { ToastProvider, useToast } from './context/ToastContext';
import { SessionActivityProvider } from './context/SessionActivityContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastContainer } from './components/common/Toast';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { OverviewView } from './components/overview/OverviewView';
import { VerifyView } from './components/verify/VerifyView';
import { RegisterView } from './components/register/RegisterView';
import { SkillAnalysisView } from './components/skills/SkillAnalysisView';
import { HistoryView } from './components/history/HistoryView';
import { UserManagementView } from './components/admin/UserManagementView';
import { ProfileView } from './components/profile/ProfileView';
import { LoginModal } from './components/auth/LoginModal';

const MainApp: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ActiveTab>('overview');
  const [blockchainStatus, setBlockchainStatus] = useState<BlockchainStatusResponse | null>(null);
  const [statusLoading, setStatusLoading] = useState(false);
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);

  // Cross-tab transfer state (e.g. from Verify to Skills)
  const [skillsInitialText, setSkillsInitialText] = useState<string>('');

  const { addToast } = useToast();
  const { user, isAdmin, isIssuer, isRecruiter } = useAuth();

  const fetchStatus = useCallback(async () => {
    setStatusLoading(true);

    // 1. Health check
    try {
      await api.getHealth();
      setBackendHealthy(true);
      setBackendError(null);
    } catch (err: any) {
      setBackendHealthy(false);
      const msg = err instanceof ApiError ? err.message : 'Backend unreachable';
      setBackendError(msg);
    }

    // 2. Blockchain status check
    try {
      const bcRes = await api.getBlockchainStatus();
      setBlockchainStatus(bcRes);
    } catch (err: any) {
      console.warn('Blockchain status query failed:', err);
    } finally {
      setStatusLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStatus();

    // Periodic check every 30 seconds
    const interval = setInterval(() => {
      fetchStatus();
    }, 30000);

    return () => clearInterval(interval);
  }, [fetchStatus]);

  // If activeTab is admin but user is not admin, redirect to overview
  useEffect(() => {
    if (activeTab === 'admin' && !(isAdmin || isIssuer)) {
      setActiveTab('overview');
    }
    if (activeTab === 'profile' && !isRecruiter) {
      setActiveTab('overview');
    }
  }, [activeTab, isAdmin, isIssuer, isRecruiter]);

  const handleNavigateToSkills = (extractedText: string) => {
    setSkillsInitialText(extractedText);
    setActiveTab('skills');
    addToast('info', 'Document text loaded into Skill Analysis');
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100 font-sans">
      {/* Desktop Sidebar */}
      <div className="hidden md:flex h-full">
        <Sidebar
          activeTab={activeTab}
          onTabChange={setActiveTab}
          blockchainStatus={blockchainStatus}
          statusLoading={statusLoading}
          backendHealthy={backendHealthy}
          onOpenLogin={() => setIsLoginModalOpen(true)}
        />
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        <Header
          activeTab={activeTab}
          onTabChange={setActiveTab}
          blockchainStatus={blockchainStatus}
          onRefreshStatus={() => {
            fetchStatus();
            addToast('info', 'Checking node & smart contract status...');
          }}
          statusLoading={statusLoading}
          backendHealthy={backendHealthy}
          onOpenLogin={() => setIsLoginModalOpen(true)}
        />

        <main className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-6 max-w-7xl w-full mx-auto">
          {activeTab === 'overview' && (
            <OverviewView
              blockchainStatus={blockchainStatus}
              backendHealthy={backendHealthy}
              backendError={backendError}
              onNavigate={setActiveTab}
              onRefresh={fetchStatus}
            />
          )}

          {activeTab === 'verify' && (
            <VerifyView
              onNavigateToSkills={handleNavigateToSkills}
              onNavigateTab={setActiveTab}
              contractAddress={blockchainStatus?.contract_address}
            />
          )}

          {activeTab === 'register' && (
            <RegisterView
              blockchainStatus={blockchainStatus}
              onNavigateTab={setActiveTab}
              onOpenLogin={() => setIsLoginModalOpen(true)}
            />
          )}

          {activeTab === 'skills' && (
            <SkillAnalysisView
              initialText={skillsInitialText}
              onClearInitialText={() => setSkillsInitialText('')}
            />
          )}

          {activeTab === 'history' && (
            <HistoryView
              onNavigateTab={setActiveTab}
              contractAddress={blockchainStatus?.contract_address}
              onOpenLogin={() => setIsLoginModalOpen(true)}
            />
          )}

          {activeTab === 'profile' && <ProfileView />}

          {activeTab === 'admin' && (isAdmin || isIssuer) && <UserManagementView />}
        </main>
      </div>

      {/* Login Modal */}
      <LoginModal isOpen={isLoginModalOpen} onClose={() => setIsLoginModalOpen(false)} />

      {/* Global Toast Container */}
      <ToastContainer />
    </div>
  );
};

export default function App() {
  return (
    <ToastProvider>
      <SessionActivityProvider>
        <AuthProvider>
          <MainApp />
        </AuthProvider>
      </SessionActivityProvider>
    </ToastProvider>
  );
}
