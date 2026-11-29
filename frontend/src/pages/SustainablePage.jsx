import React, { useState } from 'react';
import { Leaf, Sparkles, Check, Info, AlertCircle } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import LoadingCloud from '../components/common/LoadingCloud';
import ErrorState from '../components/common/ErrorState';

const HABIT_OPTIONS = [
  'Solo daily car commute',
  'Frequent short vehicle errands (<3 km)',
  'Heavy AC / cooling electricity usage',
  'Single-use packaging & household waste',
  'Leaving appliances on standby',
  'Burning yard / garden waste or dry leaves',
  'Using high-VOC chemical sprays & cleaners',
  'Idling vehicle in traffic or school zones',
];

export default function SustainablePage() {
  const { sessionId, selectedLocation, aqiStandard } = useSafeSky();
  const [selectedHabits, setSelectedHabits] = useState([
    'Solo daily car commute',
    'Heavy AC / cooling electricity usage',
  ]);
  const [customContext, setCustomContext] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const toggleHabit = (habit) => {
    setSelectedHabits((prev) =>
      prev.includes(habit) ? prev.filter((h) => h !== habit) : [...prev, habit]
    );
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (selectedHabits.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const res = await safeSkyApi.getSustainableSuggestions({
        session_id: sessionId,
        latitude: selectedLocation?.latitude,
        longitude: selectedLocation?.longitude,
        location_name: selectedLocation?.name,
        aqi_standard: aqiStandard,
        selected_habits: selectedHabits,
        custom_context: customContext.trim() || null,
      });
      setResult(res);
      if (!res.ai_available && res.error_detail) {
        setError(res.error_detail);
      }
    } catch (err) {
      setError(extractApiError(err, 'Unable to generate sustainable alternatives.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172554] flex items-center gap-2">
          <Leaf className="w-6 h-6 text-[#16A34A]" />
          Sustainable Living
        </h1>
        <p className="text-sm text-[#64748B] mt-1">
          Select your daily habits to receive practical low-emission alternatives adapted to local
          air and weather conditions in <strong>{selectedLocation?.name}</strong>.
        </p>
      </div>

      {/* Scientific distinction banner */}
      <div className="rounded-3xl neu-panel p-5 flex items-start gap-3">
        <Info className="w-5 h-5 text-[#1D4ED8] shrink-0 mt-0.5" />
        <div className="text-xs sm:text-sm text-[#172554]">
          <p className="font-bold">Reducing Personal Exposure vs. Reducing Emissions</p>
          <p className="mt-1 text-[#475569]">
            <strong>Exposure reduction</strong> protects your lungs right now (e.g., wearing an N95
            mask or avoiding strenuous cycling during a smog spike).{' '}
            <strong>Emission reduction</strong> cuts pollutants and greenhouse gases released into
            shared air (e.g., taking metro transit, carpooling, cutting standby power, and never
            burning open waste).
          </p>
        </div>
      </div>

      <form
        onSubmit={handleGenerate}
        className="rounded-3xl neu-panel p-6 space-y-5"
      >
        <div>
          <p className="text-xs font-semibold text-[#172554] mb-2.5">
            Select Current Daily Habits to Improve
          </p>
          <div className="flex flex-wrap gap-2">
            {HABIT_OPTIONS.map((habit) => {
              const active = selectedHabits.includes(habit);
              return (
                <button
                  key={habit}
                  type="button"
                  onClick={() => toggleHabit(habit)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'bg-[#16A34A] text-white shadow-sm'
                      : 'neu-btn-soft text-[#475569]'
                  }`}
                >
                  {active && <Check className="w-3.5 h-3.5" />}
                  {habit}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label htmlFor="sust-ctx" className="block text-xs font-semibold text-[#172554] mb-1">
            Additional Lifestyle Context (optional)
          </label>
          <input
            id="sust-ctx"
            type="text"
            value={customContext}
            onChange={(e) => setCustomContext(e.target.value)}
            placeholder="e.g., 12 km office commute, metro station 10 min walk away..."
            className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
          />
        </div>

        <button
          type="submit"
          disabled={loading || selectedHabits.length === 0}
          className="inline-flex items-center gap-2 rounded-xl bg-[#1D4ED8] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 transition disabled:opacity-60"
        >
          <Sparkles className="w-4 h-4" />
          {loading ? 'Generating Sustainable Alternatives...' : 'Suggest Sustainable Alternatives'}
        </button>
      </form>

      {loading && <LoadingCloud message="Crafting realistic sustainable swaps for your city..." />}
      {error && <ErrorState title="Sustainable Advisor Notice" message={error} />}

      {!loading && result?.suggestions && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 space-y-2 text-sm text-emerald-950">
            <p className="font-bold">{result.suggestions.summary}</p>
            <p className="text-xs leading-relaxed">
              {result.suggestions.exposure_vs_emissions_overview}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {result.suggestions.alternatives.map((alt, idx) => (
              <article
                key={idx}
                className="rounded-3xl neu-card p-5 space-y-3 text-xs"
              >
                <span className="inline-block rounded-full bg-sky-50 border border-sky-200 px-2.5 py-0.5 font-semibold text-[#1D4ED8]">
                  Habit: {alt.current_habit}
                </span>
                <h3 className="text-base font-bold text-[#172554]">{alt.suggested_alternative}</h3>
                <p className="text-[#172554] leading-relaxed">
                  <strong>Environmental benefit:</strong> {alt.environmental_benefit}
                </p>
                <p className="text-[#64748B]">
                  <strong>Exposure vs. emissions:</strong> {alt.exposure_vs_emissions_note}
                </p>
                {alt.practical_steps?.length > 0 && (
                  <ul className="list-disc pl-4 space-y-0.5 text-[#172554]">
                    {alt.practical_steps.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                )}
                <p className="rounded-xl bg-amber-50 border border-amber-200 p-2.5 text-amber-900 flex items-start gap-1.5">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>
                    <strong>Limitations & AQI precautions:</strong> {alt.limitations}
                  </span>
                </p>
              </article>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

