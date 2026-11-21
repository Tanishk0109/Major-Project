import React, { useState, useEffect, useCallback } from 'react';
import { UserProfile } from '../../types';
import { api, ApiError } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import {
  Users,
  UserPlus,
  Shield,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  Loader2,
  AlertTriangle,
  Mail,
  Lock,
  User,
} from 'lucide-react';

export const UserManagementView: React.FC = () => {
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // New User form state
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'issuer' | 'viewer' | 'recruiter'>('issuer');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const { isAdmin, isIssuer, user: currentAdmin } = useAuth();
  const canManageAccounts = isAdmin || isIssuer;
  const { addToast } = useToast();

  const fetchUsers = useCallback(async () => {
    if (!canManageAccounts) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.listUsers();
      setUsers(data);
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to load user accounts.';
      setError(msg);
    } finally {
      setIsLoading(false);
    }
  }, [canManageAccounts]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    if (password.length < 8) {
      setFormError('Password must be at least 8 characters long.');
      return;
    }

    setIsSubmitting(true);
    try {
      const newUser = await api.createUser({
        name: name.trim(),
        email: email.trim(),
        password,
        role,
      });

      addToast('success', `Created ${role.toUpperCase()} account for ${newUser.email}`);
      setUsers((prev) => [newUser, ...prev]);
      setName('');
      setEmail('');
      setPassword('');
      setRole('issuer');
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to create user account.';
      setFormError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleToggleStatus = async (user: UserProfile) => {
    if (user.id === currentAdmin?.id) {
      addToast('error', 'Cannot deactivate your own active admin account.');
      return;
    }

    try {
      const updated = await api.updateUserStatus(user.id, !user.is_active);
      setUsers((prev) => prev.map((u) => (u.id === user.id ? updated : u)));
      addToast(
        'info',
        `Account ${updated.is_active ? 'activated' : 'deactivated'} for ${updated.email}`
      );
    } catch (err: any) {
      addToast('error', 'Failed to update status', err.message);
    }
  };

  if (!canManageAccounts) {
    return (
      <div className="custom-card p-8 text-center space-y-3">
        <Shield className="w-10 h-10 text-rose-400 mx-auto" />
        <h3 className="text-base font-bold text-slate-100">Account Management Access Required</h3>
        <p className="text-xs text-slate-400 max-w-sm mx-auto">
          Account provisioning is available to administrators and issuers. Administrator privileges are protected.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Create User Card */}
      <div className="custom-card p-6 space-y-4">
        <div className="pb-3 border-b border-slate-800">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <UserPlus className="w-5 h-5 text-blue-400" />
            Account Configuration
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Create recruiter, viewer, and issuer accounts directly. Issuers cannot manage administrator accounts.
          </p>
        </div>

        <form onSubmit={handleCreateUser} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="space-y-1">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <User className="w-3 h-3 text-blue-400" /> Full Name
              </label>
              <input
                type="text"
                placeholder="Dr. S. K. Murthy"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className="custom-input w-full"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <Mail className="w-3 h-3 text-blue-400" /> Email Address
              </label>
              <input
                type="email"
                placeholder="issuer@sit.ac.in"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="custom-input w-full"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <Lock className="w-3 h-3 text-blue-400" /> Password (min 8 chars)
              </label>
              <input
                type="password"
                placeholder="Temporary password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="custom-input w-full"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <ShieldCheck className="w-3 h-3 text-blue-400" /> Role
              </label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as 'issuer' | 'viewer' | 'recruiter')}
                className="custom-input w-full bg-slate-950"
              >
                <option value="issuer">Issuer (Can Register & Revoke)</option>
                <option value="viewer">Viewer (Read-only Verification)</option>
                <option value="recruiter">Recruiter (Résumé Profile)</option>
              </select>
            </div>
          </div>

          {formError && (
            <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
              <span>{formError}</span>
            </div>
          )}

          <div className="flex justify-end pt-1">
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-blue-600/20 flex items-center gap-2 transition-colors"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Creating Account...
                </>
              ) : (
                <>
                  <UserPlus className="w-4 h-4" />
                  Provision Account
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {/* Users Table */}
      <div className="custom-card overflow-hidden">
        <div className="p-4 sm:p-6 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
              <Users className="w-4 h-4 text-blue-400" />
              Application Users & Role Permissions ({users.length})
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Secure Argon2-hashed user directory managed in MongoDB.
            </p>
          </div>
        </div>

        {isLoading ? (
          <div className="p-12 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
            <span>Loading user accounts...</span>
          </div>
        ) : error ? (
          <div className="p-8 text-center text-xs text-rose-300">
            <p className="font-semibold">{error}</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-950/60 text-slate-400 uppercase text-[10px] font-semibold tracking-wider">
                  <th className="py-3 px-4">User</th>
                  <th className="py-3 px-4">Email</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Created</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {users.map((u) => {
                  let roleBadge = 'bg-slate-800 text-slate-300 border-slate-700';
                  if (u.role === 'admin') {
                    roleBadge = 'bg-purple-500/15 text-purple-300 border-purple-500/30';
                  } else if (u.role === 'issuer') {
                    roleBadge = 'bg-blue-500/15 text-blue-300 border-blue-500/30';
                  } else if (u.role === 'recruiter') {
                    roleBadge = 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30';
                  }

                  return (
                    <tr key={u.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-slate-200">
                        {u.name}
                        {u.id === currentAdmin?.id && (
                          <span className="ml-2 text-[10px] text-blue-400 font-normal">(You)</span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-300">{u.email}</td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${roleBadge} uppercase`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        {u.is_active ? (
                          <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Active
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[11px] text-rose-400">
                            <XCircle className="w-3.5 h-3.5" /> Deactivated
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-slate-400">
                        {new Date(u.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        {u.id !== currentAdmin?.id && (
                          <button
                            onClick={() => handleToggleStatus(u)}
                            className={`px-2.5 py-1 rounded text-[11px] font-medium border transition-colors ${
                              u.is_active
                                ? 'bg-slate-800 text-slate-300 hover:text-rose-400 hover:border-rose-500/30 border-slate-700'
                                : 'bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25 border-emerald-500/30'
                            }`}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
