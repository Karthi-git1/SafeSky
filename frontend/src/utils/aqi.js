/**
 * Accessible AQI severity styling and scale metadata.
 * Never communicates severity by color alone: always pairs icon + label + scale.
 */

export const AQI_STANDARDS = {
  US_AQI: {
    id: 'US_AQI',
    label: 'US EPA AQI',
    shortLabel: 'US AQI',
    description: 'US Environmental Protection Agency 0–500 scale',
  },
  CPCB_AQI: {
    id: 'CPCB_AQI',
    label: 'Indian CPCB AQI',
    shortLabel: 'CPCB AQI',
    description: 'India Central Pollution Control Board NAQI 0–500 scale',
  },
};

export function getSeverityStyle(severityLevel) {
  switch (severityLevel) {
    case 1:
      return {
        bg: 'bg-emerald-50',
        border: 'border-emerald-200',
        text: 'text-emerald-800',
        badgeBg: 'bg-emerald-600',
        markerHex: '#16A34A',
        statusTag: 'Low Risk',
      };
    case 2:
      return {
        bg: 'bg-sky-50',
        border: 'border-sky-200',
        text: 'text-sky-900',
        badgeBg: 'bg-sky-600',
        markerHex: '#38BDF8',
        statusTag: 'Acceptable / Mild',
      };
    case 3:
      return {
        bg: 'bg-amber-50',
        border: 'border-amber-200',
        text: 'text-amber-900',
        badgeBg: 'bg-amber-500',
        markerHex: '#F59E0B',
        statusTag: 'Sensitive Caution',
      };
    case 4:
      return {
        bg: 'bg-orange-50',
        border: 'border-orange-200',
        text: 'text-orange-900',
        badgeBg: 'bg-orange-600',
        markerHex: '#EA580C',
        statusTag: 'Elevated Risk',
      };
    case 5:
    case 6:
      return {
        bg: 'bg-red-50',
        border: 'border-red-200',
        text: 'text-red-900',
        badgeBg: 'bg-red-600',
        markerHex: '#DC2626',
        statusTag: 'High Alert',
      };
    default:
      return {
        bg: 'bg-slate-50',
        border: 'border-slate-200',
        text: 'text-slate-700',
        badgeBg: 'bg-slate-500',
        markerHex: '#64748B',
        statusTag: 'Unavailable',
      };
  }
}

export function formatTimestamp(isoString) {
  if (!isoString) return 'N/A';
  try {
    const dt = new Date(isoString);
    if (Number.isNaN(dt.getTime())) return isoString;
    return dt.toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return isoString;
  }
}

export function formatHourLabel(isoString) {
  if (!isoString) return '';
  const parts = isoString.split('T');
  return parts[1] ? parts[1].slice(0, 5) : isoString;
}

