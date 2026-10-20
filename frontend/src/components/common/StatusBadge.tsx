import React from 'react';
import { ShieldCheck, ShieldAlert, ShieldX, HelpCircle, Loader2 } from 'lucide-react';

interface StatusBadgeProps {
  status: 'verified' | 'unregistered' | 'revoked' | 'unavailable' | 'loading' | 'pending';
  size?: 'sm' | 'md' | 'lg';
  customMessage?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md', customMessage }) => {
  let bg = 'bg-slate-800 text-slate-300 border-slate-700';
  let Icon = HelpCircle;
  let text = customMessage || 'Status Unknown';

  switch (status) {
    case 'verified':
      bg = 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
      Icon = ShieldCheck;
      text = customMessage || 'Blockchain Verified';
      break;
    case 'unregistered':
      bg = 'bg-amber-500/15 text-amber-400 border-amber-500/30';
      Icon = ShieldAlert;
      text = customMessage || 'Not Registered on Chain';
      break;
    case 'revoked':
      bg = 'bg-rose-500/15 text-rose-400 border-rose-500/30';
      Icon = ShieldX;
      text = customMessage || 'Credential Revoked';
      break;
    case 'unavailable':
      bg = 'bg-slate-800/80 text-rose-400 border-rose-500/30';
      Icon = ShieldAlert;
      text = customMessage || 'Blockchain Unavailable';
      break;
    case 'loading':
      bg = 'bg-blue-500/15 text-blue-400 border-blue-500/30';
      Icon = Loader2;
      text = customMessage || 'Verifying On-Chain...';
      break;
    case 'pending':
      bg = 'bg-blue-500/15 text-blue-400 border-blue-500/30';
      Icon = Loader2;
      text = customMessage || 'Processing Transaction...';
      break;
  }

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs gap-1.5',
    md: 'px-3 py-1.5 text-xs font-medium gap-2',
    lg: 'px-4 py-2 text-sm font-semibold gap-2.5',
  };

  const iconSizes = {
    sm: 'w-3.5 h-3.5',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border shadow-sm ${bg} ${sizeClasses[size]}`}
    >
      <Icon className={`${iconSizes[size]} ${status === 'loading' || status === 'pending' ? 'animate-spin' : ''}`} />
      <span>{text}</span>
    </span>
  );
};
