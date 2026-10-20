import React, { useState, useEffect } from 'react';
import { ActiveTab, BlockchainStatusResponse, DashboardStatistics } from '../../types';
import { useSessionActivity } from '../../context/SessionActivityContext';
import { useToast } from '../../context/ToastContext';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import {
  Server,
  Layers,
  ShieldCheck,
  FilePlus2,
  Sparkles,
  ExternalLink,
  Copy,
  Clock,
  CheckCircle2,
  AlertCircle,
  FileText,
  Activity,
  ArrowRight,
  Database,
  History,
  Users,
  Ban,
} from 'lucide-react';

interface OverviewViewProps {
  blockchainStatus: BlockchainStatusResponse | null;
  backendHealthy: boolean | null;
  backendError: string | null;
  onNavigate: (tab: ActiveTab) => void;
  onRefresh: () => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  blockchainStatus,
  backendHealthy,
  backendError,
  onNavigate,
}) => {
  const { activities } = useSessionActivity();
  const { addToast } = useToast();
  const { isAdmin } = useAuth();

  const [stats, setStats] = useState<DashboardStatistics | null>(null);
  const [statsLoading, setStatsLoading] = useState(false);

  useEffect(() => {
    let isMounted = true;
    const fetchStats = async () => {
      setStatsLoading(true);
      try {
        const data = await api.getStatistics();
        if (isMounted) setStats(data);
      } catch (err) {
        console.warn('Failed to load dashboard statistics:', err);
      } finally {
        if (isMounted) setStatsLoading(false);
      }
    };
    fetchStats();
    return () => {
      isMounted = false;
    };
  }, []);

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    addToast('success', `${label} copied to clipboard`);
  };

  const formatAddress = (addr?: string) => {
    if (!addr) return '—';
    if (addr.length < 14) return addr;
    return `${addr.substring(0, 8)}...${addr.substring(addr.length - 6)}`;
  };

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-blue-950/80 via-slate-900 to-indigo-950/80 border border-blue-900/40 p-6 sm:p-8">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-blue-500/10 border border-blue-500/20 text-xs text-blue-400 font-medium mb-3">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" />
            Ethereum Sepolia & Gemini 3.8 Intelligence
          </div>
          <h2 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
            Cryptographic Credential Verification & AI Extraction
          </h2>
          <p className="text-sm text-slate-300 mt-2 leading-relaxed">
            BlockIntel verifies academic certificates and transcripts by checking their SHA-256 digital
            fingerprint against an immutable smart contract on Ethereum Sepolia. Extracted document text
            is analyzed via Google Gemini AI to uncover grounded competencies and projects.
          </p>

          <div className="flex flex-wrap items-center gap-3 mt-5">
            <button
              onClick={() => onNavigate('verify')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md shadow-blue-600/30 transition-colors"
            >
              <ShieldCheck className="w-4 h-4" />
              Verify a Credential
            </button>
            <button
              onClick={() => onNavigate('register')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
            >
              <FilePlus2 className="w-4 h-4" />
              Issuer Portal
            </button>
            <button
              onClick={() => onNavigate('skills')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
            >
              <Sparkles className="w-4 h-4 text-purple-400" />
              AI Skill Extraction
            </button>
          </div>
        </div>
      </div>

      {/* Connectivity & Node Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Backend Connectivity */}
        <div className="custom-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Server className="w-4 h-4 text-blue-400" />
              Backend FastAPI
            </span>
            {backendHealthy ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                <CheckCircle2 className="w-3 h-3" /> Online
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded-full border border-rose-500/20">
                <AlertCircle className="w-3 h-3" /> Unavailable
              </span>
            )}
          </div>
          <div>
            <p className="text-xl font-bold text-slate-100">
              {backendHealthy ? '127.0.0.1:8000' : 'Disconnected'}
            </p>
            <p className="text-xs text-slate-400 mt-1">
              {backendHealthy
                ? 'REST endpoints active: validation, skills, and blockchain'
                : backendError || 'Ensure python -m uvicorn app.main:app is running'}
            </p>
          </div>
          <div className="text-[11px] font-mono text-slate-400 pt-2 border-t border-slate-800 flex justify-between">
            <span>Health Endpoint:</span>
            <span className="text-slate-300">GET /health</span>
          </div>
        </div>

        {/* Blockchain Status */}
        <div className="custom-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Layers className="w-4 h-4 text-blue-400" />
              Blockchain Network
            </span>
            {blockchainStatus?.connected ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                <CheckCircle2 className="w-3 h-3" /> Connected
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded-full border border-amber-500/20">
                <AlertCircle className="w-3 h-3" /> Offline
              </span>
            )}
          </div>
          <div>
            <p className="text-xl font-bold text-slate-100">
              {blockchainStatus?.network || 'Sepolia'}{' '}
              <span className="text-xs font-normal text-slate-400">
                (Chain ID: {blockchainStatus?.chain_id || 11155111})
              </span>
            </p>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-xs font-mono text-slate-300 truncate">
                Contract: {formatAddress(blockchainStatus?.contract_address)}
              </span>
              {blockchainStatus?.contract_address && (
                <>
                  <button
                    onClick={() => copyToClipboard(blockchainStatus.contract_address, 'Contract address')}
                    title="Copy contract address"
                    className="text-slate-400 hover:text-slate-200"
                  >
                    <Copy className="w-3 h-3" />
                  </button>
                  <a
                    href={`https://sepolia.etherscan.io/address/${blockchainStatus.contract_address}`}
                    target="_blank"
                    rel="noreferrer"
                    title="View on Sepolia Etherscan"
                    className="text-blue-400 hover:text-blue-300"
                  >
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </>
              )}
            </div>
          </div>
          <div className="text-[11px] font-mono text-slate-400 pt-2 border-t border-slate-800 flex justify-between">
            <span>Smart Contract:</span>
            <span className="text-slate-300">CredentialRegistry.sol</span>
          </div>
        </div>

        {/* Issuer Status */}
        <div className="custom-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-blue-400" />
              Issuer Authorization
            </span>
            {blockchainStatus?.wallet_is_authorized_issuer ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                Authorized
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded-full border border-amber-500/20">
                Unauthorized
              </span>
            )}
          </div>
          <div>
            <p className="text-xl font-bold text-slate-100">
              {blockchainStatus?.wallet_is_authorized_issuer ? 'Issuer Active' : 'Read-Only Mode'}
            </p>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-xs font-mono text-slate-300 truncate">
                Wallet: {formatAddress(blockchainStatus?.wallet_address)}
              </span>
              {blockchainStatus?.wallet_address && (
                <button
                  onClick={() => copyToClipboard(blockchainStatus.wallet_address, 'Backend wallet address')}
                  title="Copy backend wallet address"
                  className="text-slate-400 hover:text-slate-200"
                >
                  <Copy className="w-3 h-3" />
                </button>
              )}
            </div>
          </div>
          <div className="text-[11px] font-mono text-slate-400 pt-2 border-t border-slate-800 flex justify-between">
            <span>Owner:</span>
            <span className="text-slate-300 truncate max-w-[140px]">
              {formatAddress(blockchainStatus?.contract_owner)}
            </span>
          </div>
        </div>
      </div>

      {/* MongoDB Persistent Credential Ledger Metrics */}
      <div className="custom-card p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-2">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center border border-emerald-500/20">
              <Database className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-100 text-sm">
                MongoDB Persistence & Blockchain Ledger Metrics
              </h3>
              <p className="text-xs text-slate-400">
                Authoritative persistence tracking registered documents, revoked certificates, and issuers.
              </p>
            </div>
          </div>
          <span className="text-[11px] font-mono text-slate-400">
            Database: <span className="text-slate-300">blockintel</span>
          </span>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
            <span className="text-[11px] uppercase font-semibold text-slate-400 flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-blue-400" /> Tracked Documents
            </span>
            <p className="text-2xl font-bold text-slate-100">
              {statsLoading ? '...' : stats?.database?.total_registered ?? 0}
            </p>
            <p className="text-[11px] text-slate-500">Persisted in MongoDB</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
            <span className="text-[11px] uppercase font-semibold text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> Active on Sepolia
            </span>
            <p className="text-2xl font-bold text-emerald-300">
              {statsLoading ? '...' : stats?.database?.active_credentials ?? 0}
            </p>
            <p className="text-[11px] text-slate-500">Valid & unrevoked</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
            <span className="text-[11px] uppercase font-semibold text-rose-400 flex items-center gap-1.5">
              <Ban className="w-3.5 h-3.5 text-rose-400" /> Revoked On-Chain
            </span>
            <p className="text-2xl font-bold text-rose-300">
              {statsLoading ? '...' : stats?.database?.revoked_credentials ?? 0}
            </p>
            <p className="text-[11px] text-slate-500">Permanently invalidated</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
            <span className="text-[11px] uppercase font-semibold text-purple-400 flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-purple-400" /> Registered Users
            </span>
            <p className="text-2xl font-bold text-purple-300">
              {statsLoading ? '...' : stats?.users?.total_users ?? 0}
            </p>
            <p className="text-[11px] text-slate-500">Accounts in system</p>
          </div>
        </div>

        <p className="text-[11px] text-slate-500 italic">
          * Note: Authoritative smart contract state takes precedence. Unimported historical on-chain credentials
          remain valid even if metadata has not yet been persisted to MongoDB.
        </p>
      </div>

      {/* Quick Action Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div
          onClick={() => onNavigate('verify')}
          className="custom-card p-5 hover:border-blue-500/50 cursor-pointer transition-all group"
        >
          <div className="w-9 h-9 rounded-lg bg-blue-500/10 text-blue-400 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <h3 className="font-semibold text-slate-100 text-sm flex items-center justify-between">
            Verify Credential
            <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-blue-400 transition-colors" />
          </h3>
          <p className="text-xs text-slate-400 mt-1 leading-relaxed">
            Upload a transcript or degree PDF to extract metadata, calculate SHA-256 fingerprint, and verify.
          </p>
        </div>

        <div
          onClick={() => onNavigate('register')}
          className="custom-card p-5 hover:border-indigo-500/50 cursor-pointer transition-all group"
        >
          <div className="w-9 h-9 rounded-lg bg-indigo-500/10 text-indigo-400 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
            <FilePlus2 className="w-4 h-4" />
          </div>
          <h3 className="font-semibold text-slate-100 text-sm flex items-center justify-between">
            Register (Issuer)
            <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-indigo-400 transition-colors" />
          </h3>
          <p className="text-xs text-slate-400 mt-1 leading-relaxed">
            Record credential SHA-256 fingerprint into Sepolia smart contract with immutable confirmation.
          </p>
        </div>

        <div
          onClick={() => onNavigate('history')}
          className="custom-card p-5 hover:border-emerald-500/50 cursor-pointer transition-all group"
        >
          <div className="w-9 h-9 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
            <History className="w-4 h-4" />
          </div>
          <h3 className="font-semibold text-slate-100 text-sm flex items-center justify-between">
            Credential History
            <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-emerald-400 transition-colors" />
          </h3>
          <p className="text-xs text-slate-400 mt-1 leading-relaxed">
            Search, inspect audit logs, and revoke documents directly in the MongoDB persistent record.
          </p>
        </div>

        <div
          onClick={() => onNavigate('skills')}
          className="custom-card p-5 hover:border-purple-500/50 cursor-pointer transition-all group"
        >
          <div className="w-9 h-9 rounded-lg bg-purple-500/10 text-purple-400 flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
            <Sparkles className="w-4 h-4" />
          </div>
          <h3 className="font-semibold text-slate-100 text-sm flex items-center justify-between">
            AI Skill Extraction
            <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-purple-400 transition-colors" />
          </h3>
          <p className="text-xs text-slate-400 mt-1 leading-relaxed">
            Extract competencies, tools, frameworks, and projects using structured Gemini AI intelligence.
          </p>
        </div>
      </div>

      {/* Real Session Activity (Strictly based on real session actions) */}
      <div className="custom-card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-semibold text-slate-100 text-sm flex items-center gap-2">
              <Activity className="w-4 h-4 text-blue-400" />
              Current Session Activity Log
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Live audit record of actions performed in this browser session.
            </p>
          </div>
          <span className="text-xs text-slate-400 font-mono">
            {activities.length} {activities.length === 1 ? 'event' : 'events'} recorded
          </span>
        </div>

        {activities.length === 0 ? (
          <div className="p-8 text-center border border-dashed border-slate-800 rounded-xl bg-slate-950/40">
            <Clock className="w-8 h-8 mx-auto text-slate-600 mb-2" />
            <p className="text-sm font-medium text-slate-300">No session events recorded yet</p>
            <p className="text-xs text-slate-500 mt-1 max-w-sm mx-auto">
              Perform a credential verification, register a new PDF hash on Sepolia, or run an AI skill extraction to populate this activity log.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-800/80">
            {activities.map((act) => {
              let badgeBg = 'bg-slate-800 text-slate-300';
              if (act.status === 'success') badgeBg = 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
              if (act.status === 'warning') badgeBg = 'bg-amber-500/10 text-amber-400 border border-amber-500/20';
              if (act.status === 'error') badgeBg = 'bg-rose-500/10 text-rose-400 border border-rose-500/20';

              return (
                <div key={act.id} className="py-3 flex items-start justify-between gap-4">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center flex-shrink-0 text-slate-300 mt-0.5">
                      <FileText className="w-4 h-4" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-xs font-semibold text-slate-200">{act.title}</p>
                        <span className={`px-2 py-0.5 text-[10px] rounded-full font-medium ${badgeBg}`}>
                          {act.status}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 truncate mt-0.5">{act.details}</p>
                      {act.sha256 && (
                        <p className="text-[11px] font-mono text-slate-500 truncate mt-0.5">
                          Hash: {act.sha256}
                        </p>
                      )}
                      {act.txHash && (
                        <a
                          href={`https://sepolia.etherscan.io/tx/${act.txHash}`}
                          target="_blank"
                          rel="noreferrer"
                          className="text-[11px] font-mono text-blue-400 hover:underline flex items-center gap-1 mt-0.5"
                        >
                          Tx: {formatAddress(act.txHash)}
                          <ExternalLink className="w-2.5 h-2.5" />
                        </a>
                      )}
                    </div>
                  </div>
                  <span className="text-[11px] text-slate-500 flex-shrink-0 font-mono">
                    {act.timestamp.toLocaleTimeString()}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
