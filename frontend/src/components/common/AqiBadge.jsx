import React from 'react';
import { ShieldCheck, AlertTriangle, AlertOctagon, Info, CloudOff } from 'lucide-react';
import { getSeverityStyle } from '../../utils/aqi';

function SeverityIcon({ level, className = 'w-4 h-4' }) {
  if (level === 1) return <ShieldCheck className={className} aria-hidden="true" />;
  if (level === 2) return <Info className={className} aria-hidden="true" />;
  if (level === 3 || level === 4) return <AlertTriangle className={className} aria-hidden="true" />;
  if (level >= 5) return <AlertOctagon className={className} aria-hidden="true" />;
  return <CloudOff className={className} aria-hidden="true" />;
}

export default function AqiBadge({ classification, compact = false }) {
  const level = classification?.severity_level ?? 0;
  const style = getSeverityStyle(level);
  const label = classification?.category || 'Unavailable';
  const stdLabel = classification?.standard_label || 'AQI';
  const value = classification?.value;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium ${style.bg} ${style.border} ${style.text} ${
        compact ? 'px-2.5 py-0.5 text-xs' : 'px-3 py-1 text-sm'
      }`}
    >
      <SeverityIcon level={level} className={compact ? 'w-3.5 h-3.5' : 'w-4 h-4'} />
      <span>{label}</span>
      {value !== null && value !== undefined && (
        <span className="font-semibold">({value})</span>
      )}
      <span className="opacity-75 text-[11px]">· {stdLabel}</span>
    </span>
  );
}

