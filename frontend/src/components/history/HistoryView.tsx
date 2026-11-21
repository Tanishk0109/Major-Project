import React, { useState, useEffect, useCallback } from 'react';
import { CredentialHistoryItem, ActiveTab } from '../../types';
import { api, ApiError } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { useSessionActivity } from '../../context/SessionActivityContext';
import {
  History,
  Search,
  ExternalLink,
  Copy,
  ShieldAlert,
  ShieldCheck,
  ShieldX,
  AlertTriangle,
  Loader2,
  ChevronLeft,
  ChevronRight,
  FileText,
  Clock,
  Info,
  CheckCircle2,
  Eye,
  X,
} from 'lucide-react';

interface HistoryViewProps {
  onNavigateTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
  contractAddress?: string;
}

export const HistoryView: React.FC<HistoryViewProps> = ({ onNavigateTab, onOpenLogin }) => {
  const [items, setItems] = useState<CredentialHistoryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [searchQuery, setSearchQuery] = useState('');
  const [source, setSource] = useState<'mongodb' | 'sepolia'>('mongodb');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Revocation state
  const [selectedForRevoke, setSelectedForRevoke] = useState<CredentialHistoryItem | null>(null);
  const [isRevoking, setIsRevoking] = useState(false);
  const [revokeError, setRevokeError] = useState<string | null>(null);

  // Detail Modal state
  const [selectedDetails, setSelectedDetails] = useState<any | null>(null);
  const [isLoadingDetails, setIsLoadingDetails] = useState(false);

  const { isAuthenticated, isIssuer } = useAuth();
  const { addToast } = useToast();
  const { addActivity } = useSessionActivity();

  const fetchHistory = useCallback(async (p: number, q: string) => {
    if (!isAuthenticated) return;
    setIsLoading(true);
    setError(null);
    try {
      const res = source === 'sepolia'
        ? await api.getSepoliaHistory(p, 10, q)
        : await api.getHistory(p, 10, q);
      setItems(res.items);
      setTotal(res.total);
      setPages(res.pages);
      setPage(res.page);
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to load credential history';
      setError(msg);
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated, source]);

  useEffect(() => {
    if (isAuthenticated) {
      fetchHistory(page, searchQuery);
    }
  }, [fetchHistory, page, isAuthenticated]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchHistory(1, searchQuery);
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    addToast('success', `${label} copied to clipboard`);
  };

  const handleConfirmRevoke = async () => {
    if (!selectedForRevoke) return;

    setIsRevoking(true);
    setRevokeError(null);

    try {
      const res = await api.revokeCredential(selectedForRevoke.credential_hash);
      addToast('success', 'Credential successfully revoked on Ethereum Sepolia!');

      addActivity({
        type: 'revoke',
        title: 'Credential Revoked on Sepolia',
        filename: selectedForRevoke.filename,
        status: 'warning',
        details: 'Revoked on-chain. Active verification will now fail.',
        sha256: selectedForRevoke.credential_hash,
        txHash: res.transaction_hash,
      });

      // Update row in state
      setItems((prev) =>
        prev.map((item) =>
          item.credential_hash === selectedForRevoke.credential_hash
            ? { ...item, is_revoked: true, revocation_tx_hash: res.transaction_hash, revoked_at: new Date().toISOString() }
            : item
        )
      );

      setSelectedForRevoke(null);
      void fetchHistory(page, searchQuery);
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Revocation failed.';
      setRevokeError(msg);
      addToast('error', 'Revocation Failed', msg);
    } finally {
      setIsRevoking(false);
    }
  };

  const handleViewDetails = async (hash: string) => {
    setIsLoadingDetails(true);
    setSelectedDetails(null);
    try {
      const details = await api.getCredentialDetails(hash);
      setSelectedDetails(details);
    } catch (err: any) {
      addToast('error', 'Failed to fetch credential details', err.message);
    } finally {
      setIsLoadingDetails(false);
    }
  };

  const formatHash = (h: string) => {
    if (h.length < 16) return h;
    return `${h.substring(0, 10)}...${h.substring(h.length - 8)}`;
  };

  if (!isAuthenticated) {
    return (
      <div className="custom-card p-8 text-center space-y-4">
        <div className="w-12 h-12 rounded-xl bg-blue-600/10 text-blue-400 mx-auto flex items-center justify-center">
          <History className="w-6 h-6" />
        </div>
        <div>
          <h3 className="text-base font-bold text-slate-100">Authentication Required</h3>
          <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
            Please log in with an authorized issuer or administrator account to view persistent credential history
            and audit records.
          </p>
        </div>
        <button
          onClick={onOpenLogin}
          className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md shadow-blue-600/20 transition-colors"
        >
          Sign In
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header and Search Bar */}
      <div className="custom-card p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-800">
          <div>
            <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
              <History className="w-5 h-5 text-blue-400" />
              Persistent Credential History & Audit Records
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {source === 'sepolia'
                ? 'History rebuilt from CredentialRegistry events on Sepolia (no MongoDB dependency).'
                : 'Live records persisted in MongoDB and verified against Ethereum Sepolia.'}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center rounded-lg border border-slate-800 bg-slate-950/70 p-0.5">
              {(['mongodb', 'sepolia'] as const).map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => {
                    setSource(option);
                    setPage(1);
                  }}
                  className={`px-3 py-1.5 rounded-md text-[11px] font-semibold transition-colors ${
                    source === option
                      ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {option === 'mongodb' ? 'MongoDB' : 'Sepolia'}
                </button>
              ))}
            </div>
            <span className="text-xs font-mono text-slate-400">
              {total} {total === 1 ? 'record' : 'records'}
            </span>
          </div>
        </div>

        {/* Search input */}
        <form onSubmit={handleSearchSubmit} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              placeholder={source === 'sepolia'
                ? 'Search by SHA-256, tx hash or issuer address...'
                : 'Search by filename or SHA-256 fingerprint...'}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="custom-input w-full pl-9"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 border border-slate-700 transition-colors"
          >
            Search
          </button>
        </form>
      </div>

      {/* History Data Table */}
      <div className="custom-card overflow-hidden">
        {isLoading ? (
          <div className="p-12 text-center text-xs text-slate-400 flex flex-col items-center gap-3">
            <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
            <span>
              Loading records from {source === 'sepolia' ? 'Sepolia' : 'MongoDB'}...
            </span>
          </div>
        ) : error ? (
          <div className="p-8 text-center text-xs text-rose-300">
            <AlertTriangle className="w-6 h-6 mx-auto mb-2 text-rose-400" />
            <p className="font-semibold">Failed to load history</p>
            <p className="text-slate-400 mt-1">{error}</p>
          </div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <Clock className="w-8 h-8 mx-auto text-slate-600" />
            <p className="text-sm font-semibold text-slate-300">No credential records found</p>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              {searchQuery
                ? 'No registered credentials match your query. Try clearing the search filter.'
                : source === 'sepolia'
                  ? 'No CredentialRegistered events found for this contract on Sepolia.'
                  : 'Credentials registered through the issuer portal will appear here with permanent on-chain receipts.'}
            </p>
            <button
              onClick={() => onNavigateTab('register')}
              className="px-4 py-2 rounded-lg bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 border border-indigo-500/30 text-xs font-semibold transition-colors"
            >
              Go to Issuer Registration
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-950/60 text-slate-400 uppercase text-[10px] font-semibold tracking-wider">
                  <th className="py-3.5 px-4">Document / Filename</th>
                  <th className="py-3.5 px-4">SHA-256 Fingerprint</th>
                  <th className="py-3.5 px-4">Issuer</th>
                  <th className="py-3.5 px-4">Registered At</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Sepolia Receipt</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-3.5 px-4 font-medium text-slate-200">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-blue-400 flex-shrink-0" />
                        <span className="truncate max-w-[180px]">{item.filename}</span>
                      </div>
                    </td>

                    <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400">
                      <div className="flex items-center gap-1.5">
                        <span title={item.credential_hash}>{formatHash(item.credential_hash)}</span>
                        <button
                          onClick={() => copyToClipboard(item.credential_hash, 'Hash')}
                          className="text-slate-500 hover:text-slate-300"
                          title="Copy full SHA-256"
                        >
                          <Copy className="w-3 h-3" />
                        </button>
                      </div>
                    </td>

                    <td className="py-3.5 px-4 text-slate-400">{item.issuer_name || 'Authorized Issuer'}</td>

                    <td className="py-3.5 px-4 text-slate-400">
                      {new Date(item.registered_at).toLocaleDateString()}
                    </td>

                    <td className="py-3.5 px-4">
                      {item.is_revoked ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-500/15 text-rose-400 border border-rose-500/30">
                          <ShieldX className="w-3 h-3" /> Revoked
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                          <ShieldCheck className="w-3 h-3" /> Active
                        </span>
                      )}
                    </td>

                    <td className="py-3.5 px-4">
                      <a
                        href={`https://sepolia.etherscan.io/tx/${item.registration_tx_hash}`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[11px] font-mono text-blue-400 hover:underline"
                        title="View registration transaction"
                      >
                        {formatHash(item.registration_tx_hash)}
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </td>

                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => handleViewDetails(item.credential_hash)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors"
                          title="Inspect Details"
                        >
                          <Eye className="w-4 h-4" />
                        </button>

                        {isIssuer && !item.is_revoked && (
                          <button
                            onClick={() => setSelectedForRevoke(item)}
                            className="px-2.5 py-1 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 text-rose-400 border border-rose-500/30 font-semibold text-[11px] transition-colors"
                          >
                            Revoke
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination controls */}
        {pages > 1 && (
          <div className="p-4 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
            <span>
              Page {page} of {pages}
            </span>
            <div className="flex items-center gap-2">
              <button
                disabled={page <= 1 || isLoading}
                onClick={() => setPage((prev) => Math.max(1, prev - 1))}
                className="p-1.5 rounded-lg border border-slate-800 hover:bg-slate-800 disabled:opacity-40 transition-colors"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                disabled={page >= pages || isLoading}
                onClick={() => setPage((prev) => Math.min(pages, prev + 1))}
                className="p-1.5 rounded-lg border border-slate-800 hover:bg-slate-800 disabled:opacity-40 transition-colors"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Confirmation Modal for Revocation */}
      {selectedForRevoke && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="custom-card max-w-md w-full p-6 space-y-4 border-rose-700/60 shadow-2xl">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-rose-500/15 text-rose-400 flex items-center justify-center flex-shrink-0">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-100">Confirm Credential Revocation</h3>
                <p className="text-xs text-rose-300">Ethereum Sepolia Blockchain Action</p>
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 text-xs space-y-2 text-slate-300 leading-relaxed">
              <p>
                You are revoking <span className="font-semibold text-slate-100">{selectedForRevoke.filename}</span>.
              </p>
              <p className="font-mono text-[11px] text-slate-400 break-all bg-slate-900 p-2 rounded border border-slate-800">
                Hash: {selectedForRevoke.credential_hash}
              </p>

              <div className="flex items-start gap-2 text-[11px] text-rose-300/90 bg-rose-950/40 p-2.5 rounded-lg border border-rose-900/50">
                <Info className="w-4 h-4 flex-shrink-0 mt-0.5 text-rose-400" />
                <span>
                  This submits a smart contract transaction on Ethereum Sepolia and permanently marks this credential
                  as REVOKED. It will no longer pass verification. This action cannot be undone.
                </span>
              </div>
            </div>

            {revokeError && (
              <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-800 text-rose-300 text-xs">
                {revokeError}
              </div>
            )}

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setSelectedForRevoke(null)}
                disabled={isRevoking}
                className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmRevoke}
                disabled={isRevoking}
                className="px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-rose-600/30 transition-colors flex items-center gap-1.5"
              >
                {isRevoking ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Submitting Revocation...
                  </>
                ) : (
                  <>
                    <ShieldAlert className="w-4 h-4" />
                    Confirm Revocation on-chain
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Details Modal */}
      {(selectedDetails || isLoadingDetails) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="custom-card max-w-lg w-full p-6 space-y-4 border-slate-700 shadow-2xl relative">
            <button
              onClick={() => setSelectedDetails(null)}
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-200"
            >
              <X className="w-4 h-4" />
            </button>

            <h3 className="text-base font-bold text-slate-100 flex items-center gap-2">
              <Eye className="w-5 h-5 text-blue-400" />
              Credential Verification & Database Details
            </h3>

            {isLoadingDetails ? (
              <div className="p-8 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
                <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
                <span>Fetching metadata...</span>
              </div>
            ) : selectedDetails ? (
              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400">SHA-256 Fingerprint</span>
                  <p className="font-mono text-slate-200 break-all select-all">
                    {selectedDetails.credential_hash}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                    <span className="text-[11px] text-slate-400">On-Chain Registered</span>
                    <p className="font-semibold text-slate-100 mt-0.5">
                      {selectedDetails.blockchain?.registered ? 'Yes' : 'No'}
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                    <span className="text-[11px] text-slate-400">On-Chain Revoked</span>
                    <p className="font-semibold text-slate-100 mt-0.5">
                      {selectedDetails.blockchain?.revoked ? 'Yes (Revoked)' : 'No (Active)'}
                    </p>
                  </div>
                </div>

                {selectedDetails.metadata && (
                  <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Persistent Metadata
                    </span>
                    <div className="space-y-1 text-slate-300">
                      <p>
                        Filename: <span className="font-mono text-slate-100">{selectedDetails.metadata.filename}</span>
                      </p>
                      <p>
                        Issuer: <span className="text-slate-100">{selectedDetails.metadata.issuer_name}</span>
                      </p>
                      <p>
                        Network: <span className="text-slate-100">{selectedDetails.metadata.network}</span>
                      </p>
                      {selectedDetails.metadata.registration_tx_hash && (
                        <p className="truncate">
                          Tx: <span className="font-mono text-blue-400">{selectedDetails.metadata.registration_tx_hash}</span>
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
};
