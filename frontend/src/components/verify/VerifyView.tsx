import React, { useState } from 'react';
import { DropZone } from '../common/DropZone';
import { StatusBadge } from '../common/StatusBadge';
import { api, ApiError } from '../../services/api';
import { ValidateCredentialResponse, VerifyHashResponse, ActiveTab } from '../../types';
import { useToast } from '../../context/ToastContext';
import { useSessionActivity } from '../../context/SessionActivityContext';
import { useAuth } from '../../context/AuthContext';
import {
  ShieldCheck,
  ShieldAlert,
  ShieldX,
  FileCheck2,
  Copy,
  Sparkles,
  ChevronDown,
  ChevronUp,
  FileText,
  User,
  GraduationCap,
  Building2,
  Calendar,
  Hash,
  Search,
  Loader2,
  BookOpen,
  AlertTriangle,
  Fuel,
  ExternalLink,
  Ban,
} from 'lucide-react';

interface VerifyViewProps {
  onNavigateToSkills: (text: string) => void;
  onNavigateTab: (tab: ActiveTab) => void;
  contractAddress?: string;
}

export const VerifyView: React.FC<VerifyViewProps> = ({
  onNavigateToSkills,
  onNavigateTab,
  contractAddress,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [validationResult, setValidationResult] = useState<ValidateCredentialResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Manual SHA-256 hash lookup state
  const [hashInput, setHashInput] = useState('');
  const [isVerifyingHash, setIsVerifyingHash] = useState(false);
  const [hashResult, setHashResult] = useState<VerifyHashResponse | null>(null);
  const [hashError, setHashError] = useState<string | null>(null);
  const [showHashSearch, setShowHashSearch] = useState(false);
  const [showExtractedText, setShowExtractedText] = useState(false);

  // Revocation Modal State (Issuer only)
  const [isRevokeModalOpen, setIsRevokeModalOpen] = useState(false);
  const [isRevoking, setIsRevoking] = useState(false);
  const [revokeTxHash, setRevokeTxHash] = useState<string | null>(null);
  const [revokeError, setRevokeError] = useState<string | null>(null);

  const { addToast } = useToast();
  const { addActivity } = useSessionActivity();
  const { user, isIssuer, isAdmin } = useAuth();
  const canRevoke = isIssuer || isAdmin;

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setValidationResult(null);
    setErrorMessage(null);
    setRevokeTxHash(null);
    setRevokeError(null);
  };

  const handleClearFile = () => {
    setSelectedFile(null);
    setValidationResult(null);
    setErrorMessage(null);
    setRevokeTxHash(null);
    setRevokeError(null);
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    addToast('success', `${label} copied to clipboard`);
  };

  const handleVerifyUpload = async () => {
    if (!selectedFile) return;

    setIsVerifying(true);
    setErrorMessage(null);
    setValidationResult(null);
    setRevokeTxHash(null);
    setRevokeError(null);

    try {
      const response = await api.validateCredential(selectedFile);
      setValidationResult(response);

      const isRevoked = response.blockchain?.checked && response.blockchain?.revoked === true;
      const isVerified = response.blockchain?.checked && response.blockchain?.valid === true && !isRevoked;
      const isUnregistered = response.blockchain?.checked && !response.blockchain?.valid && !isRevoked;

      let status: 'success' | 'warning' | 'error' = 'warning';
      let title = 'Credential Verified on Sepolia';

      if (isRevoked) {
        status = 'error';
        title = 'Credential Revoked on Sepolia';
        addToast('error', 'Credential was revoked by an authorized academic issuer!');
      } else if (isVerified) {
        status = 'success';
        title = 'Valid Blockchain Credential';
        addToast('success', 'Credential verified on Ethereum Sepolia!');
      } else if (isUnregistered) {
        status = 'warning';
        title = 'Unregistered Credential';
        addToast('warning', 'PDF is syntactically valid but its hash is NOT registered on-chain.');
      } else {
        status = 'error';
        title = 'Blockchain Verification Incomplete';
        addToast('error', response.blockchain?.message || 'Could not verify on blockchain');
      }

      addActivity({
        type: 'verify',
        title,
        filename: response.filename || selectedFile.name,
        status,
        details: isRevoked
          ? 'Credential has been revoked on Sepolia smart contract'
          : isVerified
          ? 'Certificate hash matched smart contract on Sepolia'
          : response.blockchain?.message || 'Unregistered credential',
        sha256: response.validation?.sha256,
      });
    } catch (err: any) {
      const message = err instanceof ApiError ? err.message : 'Failed to validate certificate with backend.';
      setErrorMessage(message);
      addToast('error', 'Verification Failed', message);

      addActivity({
        type: 'verify',
        title: 'Verification Failed',
        filename: selectedFile.name,
        status: 'error',
        details: message,
      });
    } finally {
      setIsVerifying(false);
    }
  };

  const handleVerifyHash = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanHash = hashInput.trim();
    if (!cleanHash) return;

    setIsVerifyingHash(true);
    setHashError(null);
    setHashResult(null);

    try {
      const response = await api.verifyCredentialHash(cleanHash);
      setHashResult(response);

      if (response.revoked) {
        addToast('error', 'Hash was found on Sepolia but is REVOKED!');
      } else if (response.valid) {
        addToast('success', 'Hash is registered and active on Ethereum Sepolia!');
      } else {
        addToast('warning', 'Hash is unregistered on Ethereum Sepolia');
      }

      addActivity({
        type: 'verify',
        title: response.revoked
          ? 'Hash Revoked on Sepolia'
          : response.valid
          ? 'Hash Verified on Sepolia'
          : 'Hash Unregistered',
        filename: 'Direct SHA-256 Check',
        status: response.revoked ? 'error' : response.valid ? 'success' : 'warning',
        details: response.message,
        sha256: response.sha256_hash,
      });
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to query smart contract.';
      setHashError(msg);
      addToast('error', 'Hash verification failed', msg);
    } finally {
      setIsVerifyingHash(false);
    }
  };

  const handleRevokeCredential = async (targetHash: string) => {
    setIsRevoking(true);
    setRevokeError(null);

    try {
      const res = await api.revokeCredential(targetHash);
      setRevokeTxHash(res.transaction_hash);
      addToast('success', 'Credential successfully revoked on Ethereum Sepolia!');

      // Update current validationResult state so UI immediately shows Revoked
      if (validationResult && validationResult.validation?.sha256 === targetHash) {
        setValidationResult({
          ...validationResult,
          blockchain: {
            ...validationResult.blockchain,
            valid: false,
            revoked: true,
            registered: true,
            message: 'Credential was successfully revoked on Ethereum Sepolia.',
          },
        });
      }

      // Also update hashResult if applicable
      if (hashResult && hashResult.sha256_hash.toLowerCase() === targetHash.toLowerCase()) {
        setHashResult({
          ...hashResult,
          valid: false,
          revoked: true,
          registered: true,
          message: 'Credential was revoked on Ethereum Sepolia.',
        });
      }

      addActivity({
        type: 'verify',
        title: 'Credential Revoked on Sepolia',
        filename: validationResult?.filename || 'Revoked Hash',
        status: 'error',
        details: `Tx: ${res.transaction_hash.substring(0, 10)}...`,
        sha256: targetHash,
        txHash: res.transaction_hash,
      });
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to revoke credential on blockchain.';
      setRevokeError(msg);
      addToast('error', 'Revocation Failed', msg);
    } finally {
      setIsRevoking(false);
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-6">
      {/* Main Verification Card */}
      <div className="custom-card p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-800 gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
              <FileCheck2 className="w-5 h-5 text-blue-400" />
              Document Upload & Blockchain Verification
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Authoritative validation: computes SHA-256 from raw file bytes and checks Ethereum Sepolia status.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowHashSearch(!showHashSearch)}
            className="text-xs font-mono text-blue-400 hover:text-blue-300 flex items-center gap-1 self-start sm:self-auto py-1 px-2.5 rounded bg-blue-500/10 border border-blue-500/20"
          >
            <Hash className="w-3.5 h-3.5" />
            {showHashSearch ? 'Hide Raw Hash Lookup' : 'Verify by Raw SHA-256'}
          </button>
        </div>

        {/* Optional Raw Hash Lookup Section */}
        {showHashSearch && (
          <div className="mt-4 p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-3">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
              <Search className="w-4 h-4 text-blue-400" />
              Query Deployed Contract by SHA-256 Fingerprint
            </div>
            <form onSubmit={handleVerifyHash} className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                placeholder="Enter 64-character hex hash (e.g. 72ef5c227781aa893649e98723f40e2dcedc3812...)"
                value={hashInput}
                onChange={(e) => setHashInput(e.target.value)}
                className="custom-input flex-1 font-mono text-xs"
              />
              <button
                type="submit"
                disabled={isVerifyingHash || !hashInput.trim()}
                className="px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-xs font-semibold text-white flex items-center justify-center gap-1.5 transition-colors"
              >
                {isVerifyingHash ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    Querying...
                  </>
                ) : (
                  <>
                    <Search className="w-3.5 h-3.5" />
                    Check Hash
                  </>
                )}
              </button>
            </form>

            {hashResult && (
              <div
                className={`p-3 rounded-lg border text-xs flex items-center justify-between ${
                  hashResult.revoked
                    ? 'bg-rose-950/40 border-rose-500/30 text-rose-200'
                    : hashResult.valid
                    ? 'bg-emerald-950/40 border-emerald-500/30 text-emerald-200'
                    : 'bg-amber-950/40 border-amber-500/30 text-amber-200'
                }`}
              >
                <div className="flex items-center gap-2">
                  {hashResult.revoked ? (
                    <Ban className="w-4 h-4 text-rose-400 flex-shrink-0" />
                  ) : hashResult.valid ? (
                    <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                  ) : (
                    <ShieldAlert className="w-4 h-4 text-amber-400 flex-shrink-0" />
                  )}
                  <div>
                    <span className="font-semibold">
                      {hashResult.revoked
                        ? 'Revoked on Sepolia: '
                        : hashResult.valid
                        ? 'Verified on Sepolia: '
                        : 'Unregistered: '}
                    </span>
                    <span>{hashResult.message}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge
                    status={hashResult.revoked ? 'revoked' : hashResult.valid ? 'verified' : 'unregistered'}
                    size="sm"
                    customMessage={hashResult.revoked ? 'Revoked' : hashResult.valid ? 'Registered' : 'Not Registered'}
                  />
                  {hashResult.valid && canRevoke && (
                    <button
                      type="button"
                      onClick={() => setIsRevokeModalOpen(true)}
                      className="px-2.5 py-1 rounded bg-rose-600/30 hover:bg-rose-600/50 text-rose-200 border border-rose-500/30 font-medium text-xs flex items-center gap-1"
                    >
                      <Ban className="w-3 h-3" />
                      Revoke
                    </button>
                  )}
                </div>
              </div>
            )}

            {hashError && (
              <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
                <ShieldX className="w-4 h-4 text-rose-400 flex-shrink-0" />
                <span>{hashError}</span>
              </div>
            )}
          </div>
        )}

        {/* Upload Zone */}
        <div className="mt-5 space-y-4">
          <DropZone
            onFileSelect={handleFileSelect}
            selectedFile={selectedFile}
            onClear={handleClearFile}
            disabled={isVerifying}
            label="Upload Academic Certificate, Transcript, or Degree (PDF, DOCX, Image, or Text)"
          />

          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2">
            <p className="text-xs text-slate-400">
              Only authentic document bytes are hashed. Native text, OCR, and DOCX extraction supported up to 10 MB.
            </p>
            <button
              onClick={handleVerifyUpload}
              disabled={!selectedFile || isVerifying}
              className="w-full sm:w-auto px-6 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-blue-600/20 flex items-center justify-center gap-2 transition-colors"
            >
              {isVerifying ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Validating & Querying Blockchain...
                </>
              ) : (
                <>
                  <ShieldCheck className="w-4 h-4" />
                  Verify Credential
                </>
              )}
            </button>
          </div>
        </div>

        {/* Error message */}
        {errorMessage && (
          <div className="mt-5 p-4 rounded-xl bg-rose-950/40 border border-rose-800/60 text-rose-200 text-xs flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-semibold text-rose-100">Verification Error</p>
              <p className="text-rose-300 leading-relaxed">{errorMessage}</p>
            </div>
          </div>
        )}
      </div>

      {/* Verification Results Section */}
      {validationResult && (
        <div className="space-y-6 animate-in fade-in-50 duration-300">
          {/* Blockchain Authoritative Result Banner */}
          {(() => {
            const bc = validationResult.blockchain;
            const isRevoked = bc?.checked && bc?.revoked === true;
            const isVerified = bc?.checked && bc?.valid === true && !isRevoked;
            const isUnregistered = bc?.checked && !bc?.valid && !isRevoked;
            const isUnavailable = !bc?.checked;

            let bannerBorder = 'border-slate-800 bg-slate-900';
            let statusTag: 'verified' | 'unregistered' | 'revoked' | 'unavailable' = 'unregistered';
            let title = 'Credential Status: Unregistered';
            let description = 'This PDF hash was not found on the Ethereum Sepolia smart contract.';

            if (isRevoked) {
              bannerBorder = 'border-rose-500/50 bg-gradient-to-r from-rose-950/70 via-slate-900 to-slate-900';
              statusTag = 'revoked';
              title = 'Credential Revoked on Ethereum Sepolia';
              description =
                'This credential was registered on-chain by an authorized issuer, but has been officially REVOKED. It will no longer pass verification.';
            } else if (isVerified) {
              bannerBorder = 'border-emerald-500/40 bg-gradient-to-r from-emerald-950/60 via-slate-900 to-slate-900';
              statusTag = 'verified';
              title = 'Cryptographically Verified on Ethereum Sepolia';
              description =
                'The SHA-256 fingerprint of this exact PDF matches an authorized record in the Sepolia smart contract and has not been revoked.';
            } else if (isUnregistered) {
              bannerBorder = 'border-amber-500/40 bg-gradient-to-r from-amber-950/60 via-slate-900 to-slate-900';
              statusTag = 'unregistered';
              title = 'Credential is NOT Registered on Blockchain';
              description =
                'The PDF format and digital text are valid, but the SHA-256 fingerprint has not been registered by an authorized issuer on Sepolia.';
            } else if (isUnavailable) {
              bannerBorder = 'border-rose-500/40 bg-gradient-to-r from-rose-950/60 via-slate-900 to-slate-900';
              statusTag = 'unavailable';
              title = 'Blockchain Node Connection Unavailable';
              description =
                'The backend could not complete verification on Sepolia RPC. Check node connectivity or try again.';
            }

            return (
              <div className={`p-6 rounded-2xl border ${bannerBorder} shadow-lg space-y-4`}>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div
                      className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 ${
                        isRevoked
                          ? 'bg-rose-500/20 text-rose-400'
                          : isVerified
                          ? 'bg-emerald-500/20 text-emerald-400'
                          : isUnregistered
                          ? 'bg-amber-500/20 text-amber-400'
                          : 'bg-rose-500/20 text-rose-400'
                      }`}
                    >
                      {isRevoked ? (
                        <Ban className="w-6 h-6" />
                      ) : isVerified ? (
                        <ShieldCheck className="w-6 h-6" />
                      ) : isUnregistered ? (
                        <ShieldAlert className="w-6 h-6" />
                      ) : (
                        <ShieldX className="w-6 h-6" />
                      )}
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-slate-100">{title}</h3>
                      <p className="text-xs text-slate-300 mt-0.5 leading-relaxed">{description}</p>
                    </div>
                  </div>
                  <div className="self-start sm:self-auto">
                    <StatusBadge status={statusTag} size="lg" />
                  </div>
                </div>

                {/* Authoritative SHA-256 Fingerprint */}
                <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                      <Hash className="w-3.5 h-3.5 text-blue-400" />
                      Authoritative SHA-256 Fingerprint (Calculated by Backend)
                    </span>
                    <button
                      onClick={() => copyToClipboard(validationResult.validation.sha256, 'SHA-256')}
                      className="inline-flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300 font-mono"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      Copy Hash
                    </button>
                  </div>
                  <p className="font-mono text-xs text-slate-200 break-all select-all bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                    {validationResult.validation.sha256}
                  </p>
                </div>

                {/* Issuer hint if unregistered */}
                {isUnregistered && (
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-2 border-t border-slate-800/80 text-xs">
                    <span className="text-slate-400">
                      Are you the authorized academic institution issuing this credential?
                    </span>
                    <button
                      onClick={() => onNavigateTab('register')}
                      className="px-3 py-1.5 rounded-lg bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 border border-indigo-500/30 font-medium text-xs flex items-center gap-1.5"
                    >
                      Register in Issuer Portal
                    </button>
                  </div>
                )}

                {/* Issuer Revocation Action if currently verified */}
                {isVerified && canRevoke && (
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-3 border-t border-slate-800/80 text-xs">
                    <span className="text-slate-400">
                      Authorized Issuer Action: Need to invalidate or retract this credential?
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setIsRevokeModalOpen(true);
                        setRevokeTxHash(null);
                        setRevokeError(null);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-rose-600/30 hover:bg-rose-600/50 text-rose-200 border border-rose-500/30 font-medium text-xs flex items-center gap-1.5 transition-colors"
                    >
                      <Ban className="w-3.5 h-3.5" />
                      Revoke on Ethereum Sepolia
                    </button>
                  </div>
                )}
              </div>
            );
          })()}

          {/* Extracted Credential Information Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {/* Left 2 cols: Structured Academic Fields */}
            <div className="lg:col-span-2 custom-card p-6 space-y-5">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <h4 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                  <GraduationCap className="w-4 h-4 text-blue-400" />
                  Extracted Credential Fields
                </h4>
                <span className="text-xs text-slate-400 font-mono">
                  {validationResult.validation.page_count} page(s) •{' '}
                  {formatFileSize(validationResult.validation.file_size_bytes)}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <User className="w-3.5 h-3.5 text-blue-400" /> Candidate / Student Name
                  </span>
                  <p className="text-sm font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.student_name || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Building2 className="w-3.5 h-3.5 text-blue-400" /> Issuing Institution
                  </span>
                  <p className="text-sm font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.institution_name || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <BookOpen className="w-3.5 h-3.5 text-blue-400" /> Degree / Program
                  </span>
                  <p className="text-sm font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.degree || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <BookOpen className="w-3.5 h-3.5 text-blue-400" /> Branch / Specialization
                  </span>
                  <p className="text-sm font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.branch || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Hash className="w-3.5 h-3.5 text-blue-400" /> Certificate / Registration No
                  </span>
                  <p className="text-sm font-mono font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.certificate_number || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-blue-400" /> Graduation Year
                  </span>
                  <p className="text-sm font-semibold text-slate-100">
                    {validationResult.validation.credential_fields.graduation_year || (
                      <span className="text-slate-500 italic font-normal">Not detected</span>
                    )}
                  </p>
                </div>
              </div>

              {/* Explicit Keywords found */}
              {validationResult.validation.credential_fields.skills_explicitly_mentioned.length > 0 && (
                <div className="pt-2">
                  <p className="text-xs font-semibold text-slate-300 mb-2">
                    Explicitly Detected Keywords in Document:
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {validationResult.validation.credential_fields.skills_explicitly_mentioned.map(
                      (skill, idx) => (
                        <span
                          key={idx}
                          className="px-2.5 py-1 rounded-md text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700"
                        >
                          {skill}
                        </span>
                      )
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Right 1 col: Extraction Metadata & Skill Trigger */}
            <div className="custom-card p-6 flex flex-col justify-between space-y-5">
              <div className="space-y-4">
                <h4 className="text-sm font-semibold text-slate-200 pb-3 border-b border-slate-800 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-blue-400" />
                  Extraction Diagnostics
                </h4>

                <div className="space-y-2.5 text-xs">
                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Extraction Method</span>
                    <span className="font-mono text-slate-200 capitalize">
                      {validationResult.validation.text_extraction.extraction_method}
                    </span>
                  </div>

                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Total Characters</span>
                    <span className="font-mono text-slate-200">
                      {validationResult.validation.text_extraction.character_count.toLocaleString()}
                    </span>
                  </div>

                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">OCR Used</span>
                    <span className="font-mono text-slate-200">
                      {validationResult.validation.text_extraction.ocr_used ? 'Yes (Tesseract)' : 'No (Native)'}
                    </span>
                  </div>

                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Text Truncated</span>
                    <span className="font-mono text-slate-200">
                      {validationResult.validation.text_extraction.truncated ? 'Yes (>12k chars)' : 'No'}
                    </span>
                  </div>
                </div>

                {/* Inspect raw extracted text toggle */}
                <button
                  type="button"
                  onClick={() => setShowExtractedText(!showExtractedText)}
                  className="w-full text-left text-xs text-slate-400 hover:text-slate-200 flex items-center justify-between py-2 px-3 rounded-lg bg-slate-950/60 border border-slate-800"
                >
                  <span>{showExtractedText ? 'Hide Document Text' : 'View Extracted Text'}</span>
                  {showExtractedText ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>

                {showExtractedText && (
                  <div className="max-h-48 overflow-y-auto p-3 rounded-lg bg-slate-950 text-slate-300 font-mono text-[11px] leading-relaxed border border-slate-800 whitespace-pre-wrap">
                    {validationResult.validation.text_extraction.extracted_text || 'No text extracted'}
                  </div>
                )}
              </div>

              {/* Action trigger: Jump to Skill Intelligence */}
              <div className="p-4 rounded-xl bg-purple-950/20 border border-purple-500/30 space-y-3">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-purple-400" />
                  <span className="text-xs font-semibold text-purple-200">Skill Analysis</span>
                </div>
                <p className="text-[11px] text-purple-300/80 leading-relaxed">
                  Extract competencies, projects, and evidence from this credential using local NLP.
                </p>
                <button
                  onClick={() =>
                    onNavigateToSkills(validationResult.validation.text_extraction.extracted_text)
                  }
                  className="w-full py-2 px-3 rounded-lg bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-md shadow-purple-600/20 transition-colors"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  Analyze Skills
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Revocation Confirmation & State Modal */}
      {isRevokeModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="custom-card max-w-lg w-full p-6 shadow-2xl border-rose-500/30 space-y-4">
            <div className="flex items-center gap-3 pb-3 border-b border-slate-800">
              <div className="w-10 h-10 rounded-xl bg-rose-500/20 text-rose-400 flex items-center justify-center flex-shrink-0">
                <Ban className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-100">Revoke Credential on Blockchain</h3>
                <p className="text-xs text-slate-400">Ethereum Sepolia Smart Contract Action</p>
              </div>
            </div>

            {revokeTxHash ? (
              <div className="space-y-4 py-2">
                <div className="p-4 rounded-xl bg-emerald-950/40 border border-emerald-500/30 text-emerald-200 text-xs space-y-2">
                  <div className="flex items-center gap-2 font-semibold text-emerald-300">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" />
                    Revocation Successfully Confirmed on Sepolia!
                  </div>
                  <p className="leading-relaxed">
                    The smart contract has recorded this credential hash as permanently revoked.
                    Future verification checks worldwide will now report this document as invalid.
                  </p>
                </div>

                <div className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 space-y-1">
                  <span className="text-[10px] font-semibold uppercase text-slate-500 tracking-wider">
                    Sepolia Transaction Hash
                  </span>
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-mono text-xs text-slate-300 truncate">{revokeTxHash}</p>
                    <a
                      href={`https://sepolia.etherscan.io/tx/${revokeTxHash}`}
                      target="_blank"
                      rel="noreferrer"
                      className="text-blue-400 hover:text-blue-300 text-xs flex items-center gap-1 font-sans font-medium shrink-0"
                    >
                      Etherscan <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => setIsRevokeModalOpen(false)}
                  className="w-full py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold"
                >
                  Close
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="p-3.5 rounded-xl bg-rose-950/30 border border-rose-500/30 text-rose-200 text-xs space-y-2">
                  <div className="flex items-center gap-1.5 font-semibold text-rose-300">
                    <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                    Irreversible Security Notice
                  </div>
                  <p className="leading-relaxed text-rose-200/90">
                    Revoking this credential will execute an on-chain transaction from the backend authorized
                    issuer wallet. Once mined, this document hash can <strong>never</strong> be re-registered or
                    pass verification again.
                  </p>
                </div>

                <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs space-y-1.5">
                  <span className="text-[10px] uppercase font-semibold text-slate-500 tracking-wider">
                    Target SHA-256 Fingerprint
                  </span>
                  <p className="font-mono text-xs text-slate-300 break-all bg-slate-900/60 p-2 rounded border border-slate-800">
                    {validationResult?.validation?.sha256 || hashResult?.sha256_hash || ''}
                  </p>
                  <div className="flex items-center gap-1.5 text-slate-400 text-[11px] pt-1">
                    <Fuel className="w-3.5 h-3.5 text-amber-400" />
                    <span>Gas cost is sponsored by the backend authorized issuer wallet</span>
                  </div>
                </div>

                {revokeError && (
                  <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-500/40 text-rose-200 text-xs">
                    {revokeError}
                  </div>
                )}

                <div className="flex items-center justify-end gap-3 pt-2">
                  <button
                    type="button"
                    disabled={isRevoking}
                    onClick={() => setIsRevokeModalOpen(false)}
                    className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    disabled={isRevoking}
                    onClick={() => {
                      const hashToRevoke =
                        validationResult?.validation?.sha256 || hashResult?.sha256_hash || '';
                      if (hashToRevoke) {
                        handleRevokeCredential(hashToRevoke);
                      }
                    }}
                    className="px-5 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-rose-600/30 flex items-center gap-1.5"
                  >
                    {isRevoking ? (
                      <>
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        Submitting Transaction...
                      </>
                    ) : (
                      <>
                        <Ban className="w-3.5 h-3.5" />
                        Confirm Revocation
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
