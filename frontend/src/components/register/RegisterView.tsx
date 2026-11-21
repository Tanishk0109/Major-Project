import React, { useState } from 'react';
import { DropZone } from '../common/DropZone';
import { StatusBadge } from '../common/StatusBadge';
import { api, ApiError } from '../../services/api';
import { RegisterCredentialResponse, BlockchainStatusResponse, ActiveTab } from '../../types';
import { useToast } from '../../context/ToastContext';
import { useSessionActivity } from '../../context/SessionActivityContext';
import { useAuth } from '../../context/AuthContext';
import {
  FilePlus2,
  AlertTriangle,
  CheckCircle2,
  Copy,
  ExternalLink,
  Loader2,
  ShieldAlert,
  ArrowRight,
  ShieldCheck,
  Fuel,
  Info,
  Hash,
  LogIn,
  Lock,
} from 'lucide-react';

interface RegisterViewProps {
  blockchainStatus: BlockchainStatusResponse | null;
  onNavigateTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

export const RegisterView: React.FC<RegisterViewProps> = ({
  blockchainStatus,
  onNavigateTab,
  onOpenLogin,
}) => {
  const { user, isAuthenticated, isIssuer, isAdmin } = useAuth();
  const canRegister = isAuthenticated && (isIssuer || isAdmin);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isConfirmModalOpen, setIsConfirmModalOpen] = useState(false);
  const [isRegistering, setIsRegistering] = useState(false);
  const [registerResult, setRegisterResult] = useState<RegisterCredentialResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<number | null>(null);

  const { addToast } = useToast();
  const { addActivity } = useSessionActivity();

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setRegisterResult(null);
    setErrorMessage(null);
    setErrorCode(null);
  };

  const handleClearFile = () => {
    setSelectedFile(null);
    setRegisterResult(null);
    setErrorMessage(null);
    setErrorCode(null);
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    addToast('success', `${label} copied to clipboard`);
  };

  const handleInitiateRegistration = () => {
    if (!selectedFile) return;
    setErrorMessage(null);
    setErrorCode(null);
    setIsConfirmModalOpen(true);
  };

  const handleConfirmRegistration = async () => {
    if (!selectedFile) return;

    setIsConfirmModalOpen(false);
    setIsRegistering(true);
    setErrorMessage(null);
    setErrorCode(null);
    setRegisterResult(null);

    try {
      const response = await api.registerCredentialUpload(selectedFile);
      setRegisterResult(response);
      addToast('success', 'Credential registered on Ethereum Sepolia!');

      addActivity({
        type: 'register',
        title: 'Credential Registered on Sepolia',
        filename: response.filename || selectedFile.name,
        status: 'success',
        details: response.message || 'Smart contract transaction mined',
        sha256: response.sha256_hash,
        txHash: response.transaction_hash,
      });
    } catch (err: any) {
      let message = 'Credential registration failed.';
      let status = 500;

      if (err instanceof ApiError) {
        message = err.message;
        status = err.status;
      }

      setErrorMessage(message);
      setErrorCode(status);

      if (status === 409) {
        addToast('warning', 'Already Registered', message);
      } else if (status === 403) {
        addToast('error', 'Issuer Unauthorized', message);
      } else {
        addToast('error', 'Registration Failed', message);
      }

      addActivity({
        type: 'register',
        title: status === 409 ? 'Duplicate Registration Blocked' : 'Registration Failed',
        filename: selectedFile.name,
        status: status === 409 ? 'warning' : 'error',
        details: message,
      });
    } finally {
      setIsRegistering(false);
    }
  };

  const isIssuerAuthorized = blockchainStatus?.wallet_is_authorized_issuer ?? false;

  return (
    <div className="space-y-6">
      {/* Authentication Guard Banner (if not logged in as issuer/admin) */}
      {!canRegister && (
        <div className="p-4 rounded-xl bg-amber-950/30 border border-amber-500/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-amber-500/20 text-amber-300 flex items-center justify-center shrink-0">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <p className="font-semibold text-amber-200">Issuer Authentication Required</p>
              <p className="text-amber-300/80 mt-0.5">
                Registering credentials executes on-chain transactions on Ethereum Sepolia and spends test ETH.
                Please sign in with an authorized Issuer or Admin account to register documents.
              </p>
            </div>
          </div>
          <button
            onClick={onOpenLogin}
            className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 shrink-0 transition-colors"
          >
            <LogIn className="w-3.5 h-3.5" />
            Sign In as Issuer
          </button>
        </div>
      )}

      {/* Issuer Authorization & Security Warning Card */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div
            className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${
              isIssuerAuthorized && canRegister
                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
            }`}
          >
            {isIssuerAuthorized && canRegister ? (
              <ShieldCheck className="w-5 h-5" />
            ) : (
              <AlertTriangle className="w-5 h-5" />
            )}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-slate-100">
                {canRegister ? `Signed in as ${user?.name}` : 'Public / Viewer Mode'}
              </span>
              <span
                className={`text-[10px] font-medium px-2 py-0.5 rounded-full ${
                  canRegister && isIssuerAuthorized
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                    : 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                }`}
              >
                {canRegister
                  ? user?.role.toUpperCase()
                  : 'LOGIN REQUIRED'}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Registration transactions are signed by the backend wallet on Ethereum Sepolia and audited in MongoDB.
            </p>
          </div>
        </div>

        <div className="text-xs font-mono text-slate-400">
          Network: <span className="text-slate-200">{blockchainStatus?.network || 'Sepolia'}</span>
        </div>
      </div>

      {/* Main Registration Card */}
      <div className="custom-card p-6">
        <div className="pb-4 border-b border-slate-800">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <FilePlus2 className="w-5 h-5 text-indigo-400" />
            Register Academic Credential on Ethereum Sepolia
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Computes the authoritative SHA-256 hash of the uploaded document and submits an on-chain registration
            transaction to the smart contract.
          </p>
        </div>

        <div className="mt-5 space-y-4">
          <DropZone
            onFileSelect={handleFileSelect}
            selectedFile={selectedFile}
            onClear={handleClearFile}
            disabled={isRegistering || !canRegister}
            label="Select Credential to Register (PDF, DOCX, Image — Max 10 MB)"
          />

          {/* Action Button & Confirmation Trigger */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Fuel className="w-4 h-4 text-amber-400" />
              <span>Consumes Sepolia test ETH for gas. Registration is permanent.</span>
            </div>
            <button
              onClick={handleInitiateRegistration}
              disabled={!selectedFile || isRegistering || !canRegister}
              className="w-full sm:w-auto px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-indigo-600/20 flex items-center justify-center gap-2 transition-colors"
            >
              {isRegistering ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Submitting Sepolia Transaction...
                </>
              ) : !canRegister ? (
                <>
                  <Lock className="w-4 h-4" />
                  Sign In to Register
                </>
              ) : (
                <>
                  <FilePlus2 className="w-4 h-4" />
                  Register on Blockchain
                </>
              )}
            </button>
          </div>
        </div>

        {/* Transaction In-Flight Progress State */}
        {isRegistering && (
          <div className="mt-5 p-5 rounded-xl bg-blue-950/30 border border-blue-500/30 space-y-3 animate-pulse">
            <div className="flex items-center gap-3">
              <Loader2 className="w-6 h-6 text-blue-400 animate-spin flex-shrink-0" />
              <div>
                <p className="text-sm font-semibold text-blue-200">
                  Submitting Transaction to Ethereum Sepolia...
                </p>
                <p className="text-xs text-blue-300/80 mt-0.5">
                  Calculating SHA-256 fingerprint, building signed transaction, and awaiting block confirmation (up to 180s).
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Error Display */}
        {errorMessage && (
          <div
            className={`mt-5 p-4 rounded-xl border text-xs flex items-start gap-3 ${
              errorCode === 409
                ? 'bg-amber-950/40 border-amber-800/60 text-amber-200'
                : 'bg-rose-950/40 border-rose-800/60 text-rose-200'
            }`}
          >
            {errorCode === 409 ? (
              <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
            ) : (
              <ShieldAlert className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5" />
            )}
            <div className="space-y-1.5 flex-1">
              <p className="font-semibold text-slate-100">
                {errorCode === 409
                  ? 'Duplicate Credential Detected (HTTP 409)'
                  : errorCode === 403
                  ? 'Issuer Authorization Error (HTTP 403)'
                  : 'Registration Error'}
              </p>
              <p className="leading-relaxed">{errorMessage}</p>

              {errorCode === 409 && (
                <div className="pt-2">
                  <button
                    onClick={() => onNavigateTab('verify')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/20 text-amber-300 border border-amber-500/30 font-medium hover:bg-amber-500/30 transition-colors"
                  >
                    Verify this Credential Now <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Registration Success Result */}
      {registerResult && (
        <div className="custom-card p-6 border-emerald-500/40 bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 shadow-xl space-y-5 animate-in fade-in-50 duration-300">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                <CheckCircle2 className="w-7 h-7" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-100">
                  Credential Successfully Registered on Blockchain
                </h3>
                <p className="text-xs text-emerald-300/90 mt-0.5">
                  The SHA-256 fingerprint has been permanently committed to the Sepolia testnet.
                </p>
              </div>
            </div>
            <StatusBadge status="verified" size="lg" customMessage="Mined & Verified" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            {/* SHA-256 Hash Card */}
            <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <Hash className="w-3.5 h-3.5 text-blue-400" />
                  SHA-256 Credential Fingerprint
                </span>
                <button
                  onClick={() => copyToClipboard(registerResult.sha256_hash, 'SHA-256')}
                  className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 font-mono"
                >
                  <Copy className="w-3 h-3" />
                  Copy
                </button>
              </div>
              <p className="font-mono text-xs text-slate-200 break-all select-all bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                {registerResult.sha256_hash}
              </p>
            </div>

            {/* Transaction Hash Card */}
            <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <Fuel className="w-3.5 h-3.5 text-emerald-400" />
                  Sepolia Transaction Hash
                </span>
                <button
                  onClick={() => copyToClipboard(registerResult.transaction_hash, 'Transaction hash')}
                  className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 font-mono"
                >
                  <Copy className="w-3 h-3" />
                  Copy
                </button>
              </div>
              <p className="font-mono text-xs text-slate-200 break-all select-all bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                {registerResult.transaction_hash}
              </p>
            </div>
          </div>

          {/* Action Row */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-3 border-t border-slate-800">
            <a
              href={`https://sepolia.etherscan.io/tx/${registerResult.transaction_hash}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 text-xs font-semibold text-blue-400 hover:text-blue-300 hover:underline"
            >
              <span>View Transaction Receipt on Sepolia Etherscan</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>

            <button
              onClick={() => onNavigateTab('verify')}
              className="w-full sm:w-auto px-5 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md shadow-blue-600/20 flex items-center justify-center gap-2 transition-colors"
            >
              <ShieldCheck className="w-4 h-4" />
              Verify this Credential in Verify View
            </button>
          </div>
        </div>
      )}

      {/* Explicit Confirmation Modal */}
      {isConfirmModalOpen && selectedFile && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="custom-card max-w-md w-full p-6 space-y-4 border-slate-700 shadow-2xl">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-500/15 text-amber-400 flex items-center justify-center flex-shrink-0">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-100">Confirm Blockchain Registration</h3>
                <p className="text-xs text-slate-400">Ethereum Sepolia Smart Contract Call</p>
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 text-xs space-y-2 text-slate-300 leading-relaxed">
              <p>
                You are about to register <span className="font-semibold text-slate-100">{selectedFile.name}</span>.
              </p>
              <div className="flex items-start gap-2 text-[11px] text-amber-300/90 bg-amber-950/30 p-2.5 rounded-lg border border-amber-900/50">
                <Info className="w-4 h-4 flex-shrink-0 mt-0.5 text-amber-400" />
                <span>
                  This action submits a live smart contract transaction on Ethereum Sepolia and consumes Sepolia
                  test ETH from the backend wallet. It cannot be undone once mined.
                </span>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setIsConfirmModalOpen(false)}
                className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmRegistration}
                className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-md shadow-indigo-600/30 transition-colors flex items-center gap-1.5"
              >
                <CheckCircle2 className="w-4 h-4" />
                Confirm & Submit Transaction
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
