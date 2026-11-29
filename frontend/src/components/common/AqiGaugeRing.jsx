import React from 'react';

const SEVERITY_STROKE = {
  1: '#16A34A', // Good
  2: '#2563EB', // Moderate / Satisfactory
  3: '#F59E0B', // Sensitive / Moderately Polluted
  4: '#EA580C', // Unhealthy / Poor
  5: '#DC2626', // Very Unhealthy / Very Poor
  6: '#991B1B', // Hazardous / Severe
};

const SEVERITY_TEXT = {
  1: 'text-[#16A34A]',
  2: 'text-[#2563EB]',
  3: 'text-[#D97706]',
  4: 'text-[#EA580C]',
  5: 'text-[#DC2626]',
  6: 'text-[#991B1B]',
};

function inferTopPollutant(pollutants) {
  if (!pollutants) return null;
  const refs = [
    { label: 'PM2.5', val: pollutants.pm2_5, limit: 15 },
    { label: 'PM10', val: pollutants.pm10, limit: 45 },
    { label: 'O₃', val: pollutants.ozone, limit: 100 },
    { label: 'NO₂', val: pollutants.nitrogen_dioxide, limit: 25 },
    { label: 'CO', val: pollutants.carbon_monoxide, limit: 4000 },
  ];
  let best = null;
  let bestRatio = -1;
  for (const r of refs) {
    if (r.val !== null && r.val !== undefined) {
      const ratio = r.val / r.limit;
      if (ratio > bestRatio) {
        bestRatio = ratio;
        best = r.label;
      }
    }
  }
  return best;
}

export default function AqiGaugeRing({ classification, pollutants }) {
  const value = classification?.value;
  const level = classification?.severity_level ?? 0;
  const category = classification?.category || 'Unavailable';
  const standardLabel = classification?.standard_label || 'AQI';
  const dominant = classification?.dominant_pollutant || inferTopPollutant(pollutants);

  const size = 200;
  const center = size / 2;
  const radius = 80;
  const circumference = 2 * Math.PI * radius;
  const clampedPct =
    value !== null && value !== undefined
      ? Math.min(1, Math.max(0.05, Number(value) / 350))
      : 0;
  const dashOffset = circumference * (1 - clampedPct);
  const strokeColor = SEVERITY_STROKE[level] || '#64748B';
  const catTextColor = SEVERITY_TEXT[level] || 'text-[#475569]';

  return (
    <div className="flex flex-col items-center shrink-0">
      {/* Sculpted Shadow-2 Donut Groove Ring directly on #ECF0F3 */}
      <div
        className="w-52 h-52 rounded-full neu-donut-groove relative flex items-center justify-center"
        role="img"
        aria-label={`${standardLabel} score ${value ?? 'unavailable'}, category ${category}${
          dominant ? `, primary pollutant ${dominant}` : ''
        }`}
      >
        <svg
          width={size}
          height={size}
          viewBox={`0 0 ${size} ${size}`}
          className="w-full h-full -rotate-90"
          aria-hidden="true"
        >
          {value !== null && value !== undefined && (
            <circle
              cx={center}
              cy={center}
              r={radius}
              fill="none"
              stroke={strokeColor}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={dashOffset}
              className="transition-all duration-700 ease-out"
            />
          )}
        </svg>

        {/* Raised Center Cutout Disc (Drop Shadow) */}
        <div className="absolute w-[124px] h-[124px] rounded-full neu-donut-center flex flex-col items-center justify-center text-center px-2.5">
          <span className="text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
            {standardLabel}
          </span>
          <span className="text-4xl font-extrabold text-[#172554] leading-none mt-1">
            {value ?? '--'}
          </span>
          <span className={`mt-1 text-xs font-bold leading-tight ${catTextColor}`}>
            {category}
          </span>
          {dominant && (
            <span className="mt-0.5 text-[10px] font-medium text-[#64748B]">
              Top: <strong className="text-[#1D4ED8]">{dominant}</strong>
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
