import React from 'react';
import { ActiveTab, BlockchainStatusResponse } from '../../types';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  ShieldCheck,
  FilePlus2,
  Sparkles,
  Layers,
  CircleDot,
  CheckCircle2,
  AlertTriangle,
  History,
  Users,
  LogIn,
  UserCheck,
} from 'lucide-react';

interface SidebarProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  blockchainStatus: BlockchainStatusResponse | null;
  statusLoading: boolean;
  backendHealthy: boolean | null;
  onOpenLogin: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onTabChange,
  blockchainStatus,
  statusLoading,
  backendHealthy,
  onOpenLogin,
}) => {
  const { user, isAuthenticated, isAdmin, isIssuer, isRecruiter } = useAuth();

  const navItems = [
    {
      id: 'overview' as ActiveTab,
      label: 'Overview',
      icon: LayoutDashboard,
      description: 'System health & stats',
    },
    {
      id: 'verify' as ActiveTab,
      label: 'Verify Credential',
      icon: ShieldCheck,
      description: 'Validate hash & on-chain status',
    },
    {
      id: 'register' as ActiveTab,
      label: 'Register Credential',
      icon: FilePlus2,
      description: 'Issuer fingerprinting',
    },
    {
      id: 'skills' as ActiveTab,
      label: 'Skill Analysis',
      icon: Sparkles,
      description: 'Local NLP extraction',
    },
    {
      id: 'history' as ActiveTab,
      label: 'Credential History',
      icon: History,
      description: 'MongoDB audits & records',
    },
  ];

  if (isRecruiter) {
    navItems.push({
      id: 'profile' as ActiveTab,
      label: 'Résumé Profile',
      icon: UserCheck,
      description: 'Linked certificate verification & skills',
    });
  }

  if (isAdmin || isIssuer) {
    navItems.push({
      id: 'admin' as ActiveTab,
      label: 'Account Configuration',
      icon: Users,
      description: 'Provision and manage accounts',
    });
  }

  return (
    <aside className="w-64 border-r border-slate-800/80 bg-slate-900/90 flex flex-col h-full shrink-0 select-none backdrop-blur-md">
      {/* Brand Header */}
      <div className="h-16 px-6 flex items-center gap-3 border-b border-slate-800/80">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-700 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
          <Layers className="w-5 h-5" />
        </div>
        <div>
          <span className="font-bold text-lg text-slate-100 tracking-tight flex items-center gap-1.5">
            BlockIntel
            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20 uppercase tracking-wider font-semibold">
              v1.0
            </span>
          </span>
          <p className="text-[11px] text-slate-400 -mt-0.5">Credential Verification & NLP</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <div className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Workflows
        </div>
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              onClick={() => onTabChange(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-colors group ${
                isActive
                  ? 'bg-blue-600 text-white font-medium shadow-sm shadow-blue-600/30'
                  : 'text-slate-300 hover:text-slate-100 hover:bg-slate-800/70'
              }`}
            >
              <Icon
                className={`w-4 h-4 shrink-0 transition-transform ${
                  isActive ? 'text-white' : 'text-slate-400 group-hover:text-blue-400'
                }`}
              />
              <div className="min-w-0">
                <p className="text-sm leading-tight truncate">{item.label}</p>
                <p
                  className={`text-[11px] truncate mt-0.5 ${
                    isActive ? 'text-blue-100/90' : 'text-slate-400'
                  }`}
                >
                  {item.description}
                </p>
              </div>
            </button>
          );
        })}
      </nav>

      {/* User Session Bar */}
      <div className="px-3 py-2 border-t border-slate-800/80 bg-slate-950/40">
        {isAuthenticated && user ? (
          <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800/80 flex items-center justify-between">
            <div className="min-w-0">
              <p className="text-xs font-semibold text-slate-200 truncate">{user.name}</p>
              <p className="text-[10px] text-slate-400 truncate">{user.email}</p>
            </div>
            <span
              className={`text-[10px] font-mono px-1.5 py-0.5 rounded uppercase font-semibold border ${
                user.role === 'admin'
                  ? 'bg-purple-500/10 text-purple-300 border-purple-500/30'
                  : user.role === 'issuer'
                  ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                  : user.role === 'recruiter'
                  ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30'
                  : 'bg-slate-500/10 text-slate-300 border-slate-500/30'
              }`}
            >
              {user.role}
            </span>
          </div>
        ) : (
          <button
            onClick={onOpenLogin}
            className="w-full p-2.5 rounded-lg bg-slate-900/60 hover:bg-slate-800/80 border border-slate-800 text-left flex items-center justify-between text-xs transition-colors group"
          >
            <div>
              <p className="text-xs font-medium text-slate-300 group-hover:text-white">Public Mode</p>
              <p className="text-[10px] text-slate-500">Sign in for issuer actions</p>
            </div>
            <LogIn className="w-4 h-4 text-blue-400 group-hover:translate-x-0.5 transition-transform" />
          </button>
        )}
      </div>

      {/* Blockchain & Node Status Card */}
      <div className="p-3 border-t border-slate-800/80 bg-slate-950/60">
        <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 space-y-2 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400 flex items-center gap-1.5 font-medium">
              <CircleDot className="w-3 h-3 text-slate-500" /> Network
            </span>
            <span className="font-mono text-slate-200">
              {blockchainStatus?.network || 'Sepolia'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Backend API</span>
            <span className="flex items-center gap-1 font-medium">
              {backendHealthy === null ? (
                <span className="text-slate-400">Checking...</span>
              ) : backendHealthy ? (
                <span className="text-emerald-400 flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Online
                </span>
              ) : (
                <span className="text-rose-400 flex items-center gap-1">
                  <AlertTriangle className="w-3 h-3" /> Offline
                </span>
              )}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Smart Contract</span>
            <span className="flex items-center gap-1 font-medium">
              {statusLoading ? (
                <span className="text-slate-400">Syncing...</span>
              ) : blockchainStatus?.connected ? (
                <span className="text-emerald-400 flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Connected
                </span>
              ) : (
                <span className="text-amber-400 flex items-center gap-1">
                  <AlertTriangle className="w-3 h-3" /> Disconnected
                </span>
              )}
            </span>
          </div>

          <div className="flex items-center justify-between pt-1 border-t border-slate-800/60">
            <span className="text-slate-400">Issuer Status</span>
            {blockchainStatus?.wallet_is_authorized_issuer ? (
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-medium text-[10px] border border-emerald-500/20">
                Authorized
              </span>
            ) : (
              <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 font-medium text-[10px] border border-amber-500/20">
                ReadOnly / Non-Issuer
              </span>
            )}
          </div>
        </div>
      </div>
    </aside>
  );
};
