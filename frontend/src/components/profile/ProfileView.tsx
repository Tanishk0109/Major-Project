import React, { useCallback, useEffect, useRef, useState } from 'react';
import { api, ApiError } from '../../services/api';
import { DropZone } from '../common/DropZone';
import { StatusBadge } from '../common/StatusBadge';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { useSessionActivity } from '../../context/SessionActivityContext';
import { ProfileCertificate, ResumeProfile } from '../../types';
import {
  AlertTriangle,
  BookOpen,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  FileText,
  GraduationCap,
  Hash,
  Link2,
  Loader2,
  ShieldCheck,
  Sparkles,
  User,
} from 'lucide-react';

const badgeStatus = (certificate: ProfileCertificate): 'verified' | 'revoked' | 'unregistered' | 'unavailable' => {
  if (certificate.status === 'fetch_failed') return 'unavailable';
  return certificate.status as 'verified' | 'revoked' | 'unregistered' | 'unavailable';
};

export const ProfileView: React.FC = () => {
  const { isAdmin, isAuthenticated } = useAuth();
  const { addToast } = useToast();
  const { addActivity } = useSessionActivity();

  const [file, setFile] = useState<File | null>(null);
  const [targetUserId, setTargetUserId] = useState('');
  const [profile, setProfile] = useState<ResumeProfile | null>(null);
  const [isLoadingProfile, setIsLoadingProfile] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [previews, setPreviews] = useState<Record<string, string>>({});
  const previewUrlsRef = useRef<Record<string, string>>({});

  const loadProfile = useCallback(async () => {
    if (!isAuthenticated) return;
    setIsLoadingProfile(true);
    try {
      setProfile(await api.getMyProfile());
      setError(null);
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 404)) {
        console.warn('Could not load résumé profile:', err);
      }
      setProfile(null);
    } finally {
      setIsLoadingProfile(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    // Load the saved profile once when the view becomes available.
    // eslint-disable-next-line react/set-state-in-effect
    loadProfile();
  }, [loadProfile]);

  useEffect(() => {
    return () => {
      Object.values(previewUrlsRef.current).forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  useEffect(() => {
    if (!profile) return;
    let cancelled = false;

    profile.certificates.forEach((certificate) => {
      if (!certificate.preview_token || previews[certificate.preview_token]) return;

      api.getProfilePreview(certificate.preview_token)
        .then((blob) => {
          if (cancelled) return;
          setPreviews((prev) => {
            const next = {
              ...prev,
              [certificate.preview_token as string]: URL.createObjectURL(blob),
            };
            previewUrlsRef.current = next;
            return next;
          });
        })
        .catch(() => {
          // Preview is optional; the status card remains useful without it.
        });
    });

    return () => {
      cancelled = true;
    };
  }, [profile, previews]);

  const handleUpload = async () => {
    if (!file) return;

    setIsUploading(true);
    setError(null);

    try {
      const response = await api.uploadResumeForProfile(
        file,
        isAdmin && targetUserId.trim() ? targetUserId.trim() : undefined,
      );
      setProfile(response.profile);
      addToast('success', 'Résumé processed and profile saved.');

      addActivity({
        type: 'profile',
        title: 'Résumé Profile Updated',
        filename: file.name,
        status: 'success',
        details: `${response.profile.certificates.length} linked certificates checked on Sepolia`,
        sha256: response.profile.source_resume_hash,
      });
    } catch (err: any) {
      const message = err instanceof ApiError ? err.message : 'Could not process the résumé.';
      setError(message);
      addToast('error', 'Résumé processing failed', message);
    } finally {
      setIsUploading(false);
    }
  };

  const copyHash = (value: string, label: string) => {
    navigator.clipboard.writeText(value);
    addToast('success', `${label} copied to clipboard`);
  };

  if (!isAuthenticated) {
    return (
      <div className="custom-card p-8 text-center space-y-3">
        <User className="w-10 h-10 mx-auto text-blue-400" />
        <h3 className="text-base font-bold text-slate-100">Sign in to use Résumé Profiles</h3>
        <p className="text-xs text-slate-400 max-w-md mx-auto">
          Upload a résumé to extract linked certificates, verify them on Ethereum Sepolia, and save
          the skills and person details to your profile.
        </p>
      </div>
    );
  }

  const details = profile?.personal_details;

  return (
    <div className="space-y-6">
      <div className="p-4 rounded-xl bg-blue-950/30 border border-blue-500/30 text-xs text-blue-200 leading-relaxed">
        <p className="font-semibold text-blue-100 flex items-center gap-2 mb-1">
          <Link2 className="w-4 h-4 text-blue-400" />
          Résumé → Linked Certificate Verification
        </p>
        <p className="text-blue-300/80">
          The backend reads text and clickable links from the uploaded document, downloads the linked
          certificates into a short-lived in-memory cache, verifies each SHA-256 fingerprint on
          Ethereum Sepolia, and stores the extracted skills, person details, and verification
          results in the user profile. No certificate bytes are written to disk.
        </p>
      </div>

      <div className="custom-card p-6 space-y-4">
        <div className="pb-3 border-b border-slate-800">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-400" />
            Upload Résumé
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            PDF, DOCX, images, or text files — maximum 10 MB. Links in text and PDF annotations are both detected.
          </p>
        </div>

        {isAdmin && (
          <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Target user ID (admin only, leave blank for your own profile)
            </label>
            <input
              value={targetUserId}
              onChange={(e) => setTargetUserId(e.target.value)}
              placeholder="MongoDB user ObjectId"
              className="custom-input mt-2 w-full font-mono text-xs"
            />
          </div>
        )}

        <DropZone
          onFileSelect={(selected) => {
            setFile(selected);
            setError(null);
          }}
          selectedFile={file}
          onClear={() => setFile(null)}
          disabled={isUploading}
          label="Select a résumé (PDF, DOCX, Image, or Text)"
        />

        {error && (
          <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-500/30 text-rose-200 text-xs flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={!file || isUploading}
          className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-semibold flex items-center gap-2"
        >
          {isUploading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Extracting, verifying & saving...
            </>
          ) : (
            <>
              <ShieldCheck className="w-4 h-4" />
              Process Résumé & Save Profile
            </>
          )}
        </button>
      </div>

      {isLoadingProfile ? (
        <div className="custom-card p-10 text-center text-xs text-slate-400 flex flex-col items-center gap-3">
          <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
          Loading saved profile...
        </div>
      ) : !profile ? (
        <div className="custom-card p-8 text-center text-xs text-slate-400">
          No saved profile yet. Upload a résumé above to create one.
        </div>
      ) : (
        <div className="space-y-6 animate-in fade-in-50 duration-300">
          {profile.warnings.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-950/30 border border-amber-500/30 text-amber-200 text-xs space-y-1">
              {profile.warnings.map((warning, index) => (
                <p key={index} className="flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-amber-400" />
                  {warning}
                </p>
              ))}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2 custom-card p-6 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
                  <GraduationCap className="w-4 h-4 text-blue-400" />
                  Résumé Person Details
                </h3>
                <span className="text-[11px] text-slate-500 flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  {new Date(profile.updated_at).toLocaleString()}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                {[
                  { icon: User, label: 'Name', value: details?.student_name },
                  { icon: Building2, label: 'Institution', value: details?.institution_name },
                  { icon: BookOpen, label: 'Degree', value: details?.degree },
                  { icon: BookOpen, label: 'Branch', value: details?.branch },
                  { icon: Hash, label: 'Certificate No.', value: details?.certificate_number },
                  { icon: Calendar, label: 'Graduation Year', value: details?.graduation_year?.toString() },
                ].map((item) => (
                  <div key={item.label} className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <item.icon className="w-3 h-3 text-blue-400" />
                      {item.label}
                    </span>
                    <p className="text-sm font-semibold text-slate-100 mt-1">
                      {item.value || <span className="text-slate-500 italic font-normal">Not detected</span>}
                    </p>
                  </div>
                ))}
              </div>

              <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                <span className="text-[10px] uppercase tracking-wider text-slate-500">Source résumé SHA-256</span>
                <div className="flex items-center justify-between gap-2 mt-1">
                  <p className="font-mono text-[11px] text-slate-300 break-all">{profile.source_resume_hash}</p>
                  <button
                    onClick={() => copyHash(profile.source_resume_hash, 'Résumé hash')}
                    className="text-blue-400 hover:text-blue-300 shrink-0"
                  >
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>

            <div className="custom-card p-6 space-y-4">
              <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2 pb-3 border-b border-slate-800">
                <Sparkles className="w-4 h-4 text-purple-400" />
                Extracted Skills
              </h3>

              {profile.explicit_skills.length > 0 && (
                <div>
                  <p className="text-[10px] uppercase tracking-wider text-slate-500 mb-2">Explicit keywords</p>
                  <div className="flex flex-wrap gap-1.5">
                    {profile.explicit_skills.map((skill) => (
                      <span key={skill} className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[11px] border border-slate-700">
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {profile.ai_skill_analysis.summary && (
                <p className="text-xs text-slate-300 leading-relaxed bg-purple-950/20 border border-purple-500/20 p-3 rounded-lg">
                  {profile.ai_skill_analysis.summary}
                </p>
              )}

              <div className="space-y-2">
                {profile.ai_skill_analysis.skills.map((skill, index) => (
                  <div key={index} className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-100">{skill.name}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                        {skill.category}
                      </span>
                    </div>
                    {skill.evidence && (
                      <p className="text-[11px] text-slate-400 italic mt-1">“{skill.evidence}”</p>
                    )}
                  </div>
                ))}
                {profile.ai_skill_analysis.skills.length === 0 && profile.explicit_skills.length === 0 && (
                  <p className="text-xs text-slate-500 italic">No skills were extracted.</p>
                )}
              </div>
            </div>
          </div>

          <div className="custom-card p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                Verified Linked Certificates ({profile.certificates.length})
              </h3>
            </div>

            {profile.certificates.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No downloadable certificate links were found.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {profile.certificates.map((certificate, index) => (
                  <div key={index} className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-slate-100 truncate">
                          {certificate.filename || 'Certificate'}
                        </p>
                        <p className="text-[11px] text-slate-500 truncate" title={certificate.url}>
                          {certificate.url}
                        </p>
                      </div>
                      <StatusBadge
                        status={badgeStatus(certificate)}
                        size="sm"
                        customMessage={
                          certificate.status === 'fetch_failed' ? 'Link Fetch Failed' : undefined
                        }
                      />
                    </div>

                    {certificate.preview_token && (
                      <div className="rounded-lg overflow-hidden border border-slate-800 bg-white">
                        {previews[certificate.preview_token] ? (
                          <img
                            src={previews[certificate.preview_token]}
                            alt={`Preview of ${certificate.filename || 'certificate'}`}
                            className="w-full h-40 object-contain"
                          />
                        ) : (
                          <div className="h-40 flex items-center justify-center text-slate-400 text-xs gap-2">
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            Loading preview...
                          </div>
                        )}
                      </div>
                    )}

                    {certificate.message && (
                      <p className="text-[11px] text-slate-400">{certificate.message}</p>
                    )}

                    {certificate.sha256 && (
                      <div className="flex items-center justify-between gap-2 p-2 rounded bg-slate-900 border border-slate-800">
                        <span className="font-mono text-[10px] text-slate-300 break-all">
                          {certificate.sha256}
                        </span>
                        <button
                          onClick={() => copyHash(certificate.sha256 as string, 'Certificate hash')}
                          className="text-blue-400 shrink-0"
                        >
                          <Copy className="w-3 h-3" />
                        </button>
                      </div>
                    )}

                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <a
                        href={certificate.final_url || certificate.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-400 hover:underline flex items-center gap-1"
                      >
                        Open source <ExternalLink className="w-3 h-3" />
                      </a>
                      {certificate.status === 'verified' && (
                        <span className="text-emerald-400 flex items-center gap-1">
                          <CheckCircle2 className="w-3 h-3" /> Active on Sepolia
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
