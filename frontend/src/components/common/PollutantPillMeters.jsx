import React from 'react';

const POLLUTANT_CONFIG = [
  {
    key: 'pm2_5',
    label: 'PM2.5',
    unit: 'µg/m³',
    guideline: 15,
    scaleMax: 60,
    guidelineLabel: 'WHO ≤15',
  },
  {
    key: 'pm10',
    label: 'PM10',
    unit: 'µg/m³',
    guideline: 45,
    scaleMax: 150,
    guidelineLabel: 'WHO ≤45',
  },
  {
    key: 'ozone',
    label: 'O₃',
    unit: 'µg/m³',
    guideline: 100,
    scaleMax: 180,
    guidelineLabel: 'WHO ≤100',
  },
  {
    key: 'nitrogen_dioxide',
    label: 'NO₂',
    unit: 'µg/m³',
    guideline: 25,
    scaleMax: 100,
    guidelineLabel: 'WHO ≤25',
  },
  {
    key: 'carbon_monoxide',
    label: 'CO',
    unit: 'µg/m³',
    guideline: 4000,
    scaleMax: 2000,
    guidelineLabel: 'WHO ≤4000',
  },
  {
    key: 'sulphur_dioxide',
    label: 'SO₂',
    unit: 'µg/m³',
    guideline: 40,
    scaleMax: 100,
    guidelineLabel: 'WHO ≤40',
  },
];

export default function PollutantPillMeters({ pollutants }) {
  return (
    <div className="space-y-4 pt-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#64748B]">
          Live Pollutant Meters
        </h3>
        <span className="text-[11px] text-[#64748B]">
          Dashed mark = safe guideline reference
        </span>
      </div>

      {/* All 6 pollutant pill meters in one clean horizontal line */}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 sm:gap-3 items-end">
        {POLLUTANT_CONFIG.map((item) => {
          const raw = pollutants?.[item.key];
          const hasVal = raw !== null && raw !== undefined;
          const pct = hasVal ? Math.min(100, Math.max(8, (raw / item.scaleMax) * 100)) : 0;
          const guidelinePct = Math.min(90, Math.max(12, (item.guideline / item.scaleMax) * 100));
          const aboveGuideline = hasVal && raw > item.guideline;

          return (
            <div
              key={item.key}
              className="flex flex-col items-center text-center"
              title={`${item.label}: ${
                hasVal ? `${raw.toFixed(1)} ${item.unit}` : 'Unavailable'
              } (${item.guidelineLabel} ${item.unit})`}
            >
              {/* Recessed vertical pill track */}
              <div
                role="progressbar"
                aria-label={`${item.label} concentration`}
                aria-valuenow={hasVal ? Number(raw.toFixed(1)) : 0}
                aria-valuemin={0}
                aria-valuemax={item.scaleMax}
                className="relative w-7 sm:w-8 h-32 rounded-full neu-inset p-[3px] flex flex-col justify-end overflow-hidden"
              >
                {item.guideline <= item.scaleMax && (
                  <div
                    aria-hidden="true"
                    style={{ bottom: `${guidelinePct}%` }}
                    className="absolute left-1 right-1 border-t border-dashed border-[#64748B]/60 z-10 pointer-events-none"
                  />
                )}

                {hasVal && (
                  <div
                    style={{ height: `${pct}%` }}
                    className="w-full rounded-full bg-gradient-to-t from-[#0052FF] via-[#1D4ED8] to-[#3B82F6] transition-all duration-500"
                  />
                )}
              </div>

              <span className="mt-2.5 text-xs font-bold text-[#172554]">{item.label}</span>
              <span className="text-xs font-semibold text-[#1E293B]">
                {hasVal ? (raw >= 100 ? Math.round(raw) : raw.toFixed(1)) : 'N/A'}
                <span className="text-[10px] font-normal text-[#64748B] ml-0.5">
                  {hasVal ? item.unit : ''}
                </span>
              </span>
              <span
                className={`text-[10px] font-medium ${
                  aboveGuideline ? 'text-amber-700' : 'text-[#64748B]'
                }`}
              >
                {item.guidelineLabel}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
