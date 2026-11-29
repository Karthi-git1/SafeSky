import React, { useEffect, useState } from 'react';
import { CalendarClock, Sun, Sunset, Moon, RefreshCw, Clock, ShieldAlert } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import LoadingCloud from '../components/common/LoadingCloud';
import ErrorState from '../components/common/ErrorState';

const PERIODS = [
  { key: 'morning', label: 'Morning', subtitle: 'Exercise, commuting & outdoor start', icon: Sun },
  { key: 'afternoon', label: 'Afternoon', subtitle: 'Work, ventilation & indoor routines', icon: Sunset },
  { key: 'evening', label: 'Evening', subtitle: 'Travel, exercise & household wind-down', icon: Moon },
];

export default function PlannerPage() {
  const { sessionId, selectedLocation, aqiStandard } = useSafeSky();
  const [focusNotes, setFocusNotes] = useState('');
  const [planResult, setPlanResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    safeSkyApi
      .getLatestPlan(sessionId)
      .then((res) => {
        if (res?.plan_record?.plan) {
          setPlanResult({
            ai_available: true,
            location_name: res.plan_record.location_name,
            aqi_standard: res.plan_record.aqi_standard,
            plan: res.plan_record.plan,
            generated_at: res.plan_record.created_at,
            data_source: 'Saved SafeSky Daily Plan',
          });
        }
      })
      .catch(() => {});
  }, [sessionId]);

  const handleGenerate = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await safeSkyApi.generateDailyPlan({
        session_id: sessionId,
        latitude: selectedLocation.latitude,
        longitude: selectedLocation.longitude,
        location_name: selectedLocation.name,
        aqi_standard: aqiStandard,
        focus_notes: focusNotes.trim() || null,
      });
      setPlanResult(res);
      if (!res.ai_available && res.error_detail) {
        setError(res.error_detail);
      }
    } catch (err) {
      setError(extractApiError(err, 'Failed to generate daily plan.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172554] flex items-center gap-2">
            <CalendarClock className="w-6 h-6 text-[#1D4ED8]" />
            Smart Daily Planner
          </h1>
          <p className="text-sm text-[#64748B] mt-1">
            Personalized Morning, Afternoon, and Evening guidance grounded in real 24-hour
            air and weather forecasts for <strong>{selectedLocation?.name}</strong>.
          </p>
        </div>
      </div>

      <form
        onSubmit={handleGenerate}
        className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center"
      >
        <input
          type="text"
          aria-label="Optional daily schedule notes"
          value={focusNotes}
          onChange={(e) => setFocusNotes(e.target.value)}
          placeholder="Optional focus (e.g., 5km run, school pickup at 4pm, grocery walk)..."
          className="flex-1 rounded-full neu-input px-5 py-3 text-sm"
        />
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-full neu-btn-primary px-6 py-3 text-sm font-semibold text-white disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          {planResult ? 'Regenerate Plan' : 'Generate Smart Plan'}
        </button>
      </form>

      {loading && <LoadingCloud message="Inspecting hourly AQI forecasts and crafting your plan..." />}
      {error && <ErrorState title="Planner Notice" message={error} onRetry={() => handleGenerate()} />}

      {!loading && planResult?.plan && (
        <div className="space-y-6">
          <div className="rounded-2xl neu-panel p-5">
            <p className="text-sm font-semibold text-[#172554]">{planResult.plan.summary}</p>
            <p className="text-xs text-[#475569] mt-2">
              {planResult.plan.forecast_window_note}
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {PERIODS.map((period) => {
              const Icon = period.icon;
              const items = planResult.plan[period.key] || [];
              return (
                <section
                  key={period.key}
                  className="rounded-3xl neu-panel p-5 space-y-4"
                >
                  <div className="flex items-center gap-3 pb-3 border-b border-white/70">
                    <div className="w-10 h-10 rounded-xl neu-inset text-[#1D4ED8] flex items-center justify-center">
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <h2 className="text-base font-bold text-[#172554]">{period.label}</h2>
                      <p className="text-xs text-[#475569]">{period.subtitle}</p>
                    </div>
                  </div>

                  <div className="space-y-4">
                    {items.map((act, idx) => (
                      <div
                        key={idx}
                        className="rounded-2xl neu-inset p-4 space-y-2 text-xs"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="text-sm font-bold text-[#172554]">
                            {act.suggested_activity}
                          </h3>
                        </div>
                        <p className="inline-flex items-center gap-1 font-semibold text-[#1D4ED8]">
                          <Clock className="w-3.5 h-3.5" />
                          {act.recommended_time}
                        </p>
                        <p className="text-[#172554] leading-relaxed">
                          <strong>Reason:</strong> {act.reason}
                        </p>
                        <p className="text-amber-900 bg-amber-50 border border-amber-200 rounded-lg p-2 flex items-start gap-1.5">
                          <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                          <span>
                            <strong>Precautions:</strong> {act.precautions}
                          </span>
                        </p>
                        <p className="text-[#64748B]">
                          <strong>Forecast context:</strong> {act.environmental_context}
                        </p>
                      </div>
                    ))}
                  </div>
                </section>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

