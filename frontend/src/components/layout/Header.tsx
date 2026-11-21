import React, { useState } from 'react';
import { ActiveTab, BlockchainStatusResponse } from '../../types';
import { useAuth } from '../../context/AuthContext';
import { Menu, X, Shield, RefreshCw, LogIn, LogOut, UserCheck } from 'lucide-react';

interface HeaderProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  blockchainStatus: BlockchainStatusResponse | null;
  onRefreshStatus: () => void;
  statusLoading: boolean;
  backendHealthy: boolean | null;
  onOpenLogin: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  onTabChange,
  blockchainStatus,
  onRefreshStatus,
  statusLoading,
  backendHealthy,
  onOpenLogin,
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { user, isAuthenticated, logout, isAdmin, isIssuer, isRecruiter } = useAuth();

  const tabTitles: Record<ActiveTab, { title: string; subtitle: string }> = {
    overview: {
      title: 'System Overview & Activity',
      subtitle: 'Monitor node health, Sepolia smart contract connectivity, and database records',
    },
    verify: {
      title: 'Credential Verification',
      subtitle: 'Authoritative PDF fingerprinting and immutable blockchain status check',
    },
    register: {
      title: 'Register Credential (Issuer)',
      subtitle: 'Commit credential SHA-256 fingerprint to Ethereum Sepolia testnet',
    },
    skills: {
      title: 'Skill Intelligence',
      subtitle: 'Extract skills, projects, and domain competencies using local NLP',
    },
    history: {
      title: 'Credential History & Audits',
      subtitle: 'Audit trail of registered and revoked credentials stored in MongoDB',
    },
    profile: {
      title: 'Résumé Profile',
      subtitle: 'Extract linked certificates, verify them on Sepolia, and save skills to the profile',
    },
    admin: {
      title: 'Account Configuration',
      subtitle: 'Provision issuer, recruiter, and viewer accounts with protected administrator access',
    },
  };

  const navItems: { id: ActiveTab; label: string }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'verify', label: 'Verify Credential' },
    { id: 'register', label: 'Register Credential' },
    { id: 'skills', label: 'Skill Analysis' },
    { id: 'history', label: 'Credential History' },
  ];

  if (isRecruiter) {
    navItems.push({ id: 'profile', label: 'Résumé Profile' });
  }

  if (isAdmin || isIssuer) {
    navItems.push({ id: 'admin', label: 'Account Configuration' });
  }

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'admin':
        return 'bg-purple-500/20 text-purple-300 border-purple-500/40';
      case 'issuer':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
      case 'recruiter':
        return 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40';
      default:
        return 'bg-slate-500/20 text-slate-300 border-slate-500/40';
    }
  };

  return (
    <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-30">
      <div className="px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Mobile menu button and Title */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            className="md:hidden p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 focus:outline-none"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle navigation"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <div>
            <h1 className="text-base sm:text-lg font-bold text-slate-100 tracking-tight leading-none">
              {tabTitles[activeTab]?.title || 'BlockIntel'}
            </h1>
            <p className="hidden sm:block text-xs text-slate-400 mt-1 truncate max-w-xl">
              {tabTitles[activeTab]?.subtitle || ''}
            </p>
          </div>
        </div>

        {/* Action Controls & Network Badge */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Refresh status button */}
          <button
            onClick={onRefreshStatus}
            disabled={statusLoading}
            title="Refresh backend & blockchain status"
            className="p-2 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg border border-slate-800 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${statusLoading ? 'animate-spin text-blue-400' : ''}`} />
          </button>

          {/* Quick status pill */}
          <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-950/80 border border-slate-800 text-xs font-mono">
            <span
              className={`w-2 h-2 rounded-full ${
                backendHealthy && blockchainStatus?.connected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
              }`}
            />
            <span className="text-slate-300 font-sans text-xs">
              {blockchainStatus?.network || 'Sepolia'}
            </span>
            {blockchainStatus?.contract_address && (
              <span className="text-slate-500 text-[11px] font-mono hidden lg:inline">
                ({blockchainStatus.contract_address.substring(0, 6)}...{blockchainStatus.contract_address.substring(38)})
              </span>
            )}
          </div>

          {/* Auth Button or User Badge */}
          {isAuthenticated && user ? (
            <div className="flex items-center gap-2 pl-2 border-l border-slate-800">
              <div className="hidden md:flex flex-col items-end">
                <span className="text-xs font-medium text-slate-200">{user.name}</span>
                <span
                  className={`text-[10px] font-semibold uppercase px-1.5 py-0.2 rounded border ${getRoleBadge(
                    user.role
                  )}`}
                >
                  {user.role}
                </span>
              </div>
              <button
                onClick={logout}
                title="Log out"
                className="p-2 text-slate-400 hover:text-rose-400 hover:bg-rose-950/30 rounded-lg border border-slate-800 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenLogin}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md shadow-blue-600/20 transition-colors"
            >
              <LogIn className="w-3.5 h-3.5" />
              <span>Issuer Sign In</span>
            </button>
          )}
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-slate-800 bg-slate-900 px-4 py-3 space-y-1">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                onTabChange(item.id);
                setMobileMenuOpen(false);
              }}
              className={`w-full text-left px-3 py-2.5 rounded-lg text-sm font-medium ${
                activeTab === item.id
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              }`}
            >
              {item.label}
            </button>
          ))}
          <div className="pt-3 mt-2 border-t border-slate-800/80 text-xs text-slate-400 flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-blue-400" />
              {blockchainStatus?.wallet_is_authorized_issuer ? 'Issuer Authorized' : 'Standard Node'}
            </span>
            <span className="font-mono text-slate-300">{blockchainStatus?.network || 'Sepolia'}</span>
          </div>
        </div>
      )}
    </header>
  );
};
