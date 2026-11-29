import React, { useEffect, useState } from 'react';
import { X, Search, Check } from 'lucide-react';
import { useSafeSky } from '../../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../../services/api';
import MascotBadge from '../common/MascotBadge';

const TRANSPORT_OPTIONS = [
  'Public Bus / Metro',
  'Private Car',
  'Two-Wheeler',
  'Walking / Cycling',
  'Carpool',
  'Work from Home',
];

const CONCERN_OPTIONS = [
  'Children or Elderly Sensitivity',
  'Asthma / Respiratory Comfort',
  'PM2.5 & Smoke',
  'Outdoor Fitness Timing',
  'Indoor Dust & Cooking Fumes',
  'Reducing Commute Emissions',
];

export default function OnboardingModal() {
  const {
    showOnboarding,
    setShowOnboarding,
    profile,
    selectedLocation,
    aqiStandard,
    saveUserProfile,
    completeGuestOnboarding,
  } = useSafeSky();

  const [form, setForm] = useState({
    display_name: profile?.display_name || '',
    city: profile?.city || selectedLocation?.name || '',
    latitude: profile?.latitude ?? selectedLocation?.latitude ?? null,
    longitude: profile?.longitude ?? selectedLocation?.longitude ?? null,
    aqi_standard: profile?.aqi_standard || aqiStandard || 'US_AQI',
    family_size: profile?.family_size || '',
    has_children: profile?.has_children ?? false,
    has_elderly: profile?.has_elderly ?? false,
    occupation: profile?.occupation || '',
    transport_preferences: profile?.transport_preferences || [],
    outdoor_exercise_habits: profile?.outdoor_exercise_habits || '',
    has_air_purifier: profile?.has_air_purifier ?? false,
    environmental_concerns: profile?.environmental_concerns || [],
  });

  const [cityQuery, setCityQuery] = useState(form.city);
  const [cityResults, setCityResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!showOnboarding) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        completeGuestOnboarding();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [showOnboarding, completeGuestOnboarding]);

  if (!showOnboarding) return null;

  const handleCitySearch = async () => {
    if (cityQuery.trim().length < 2) return;
    setSearching(true);
    try {
      const results = await safeSkyApi.searchLocations(cityQuery.trim(), 5);
      setCityResults(results);
    } catch {
      setCityResults([]);
    } finally {
      setSearching(false);
    }
  };

  const toggleItem = (field, item) => {
    setForm((prev) => {
      const list = prev[field] || [];
      return {
        ...prev,
        [field]: list.includes(item) ? list.filter((i) => i !== item) : [...list, item],
      };
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await saveUserProfile({
        is_guest: false,
        display_name: form.display_name.trim() || 'SafeSky User',
        city: form.city.trim() || selectedLocation?.name,
        latitude: form.latitude,
        longitude: form.longitude,
        aqi_standard: form.aqi_standard,
        family_size: form.family_size ? Number(form.family_size) : null,
        has_children: Boolean(form.has_children),
        has_elderly: Boolean(form.has_elderly),
        occupation: form.occupation.trim() || null,
        transport_preferences: form.transport_preferences,
        outdoor_exercise_habits: form.outdoor_exercise_habits.trim() || null,
        has_air_purifier: Boolean(form.has_air_purifier),
        environmental_concerns: form.environmental_concerns,
      });
      setShowOnboarding(false);
    } catch (err) {
      setError(extractApiError(err, 'Unable to save your profile right now.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#172554]/50 backdrop-blur-xs p-4"
    >
      <div className="rounded-3xl neu-panel max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 neu-header px-6 py-4 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <MascotBadge size="sm" />
            <div>
              <h2 id="onboarding-title" className="text-lg font-bold text-[#172554]">
                Personalize SafeSky
              </h2>
              <p className="text-xs text-[#64748B]">
                Optional profile details help tailor air quality guidance. Skip anytime for Guest Mode.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={completeGuestOnboarding}
            aria-label="Close onboarding"
            className="p-2 rounded-xl hover:bg-sky-50 text-[#64748B]"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-5">
          {error && (
            <div role="alert" className="rounded-xl bg-red-50 border border-red-200 p-3 text-xs text-red-700">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="ob-name" className="block text-xs font-semibold text-[#172554] mb-1">
                Display Name (optional)
              </label>
              <input
                id="ob-name"
                type="text"
                value={form.display_name}
                onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                placeholder="e.g., Karthika"
                className="w-full rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="ob-scale" className="block text-xs font-semibold text-[#172554] mb-1">
                Preferred AQI Scale
              </label>
              <select
                id="ob-scale"
                value={form.aqi_standard}
                onChange={(e) => setForm({ ...form, aqi_standard: e.target.value })}
                className="w-full rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              >
                <option value="US_AQI">US EPA AQI (0–500)</option>
                <option value="CPCB_AQI">Indian CPCB AQI (NAQI)</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="ob-city" className="block text-xs font-semibold text-[#172554] mb-1">
              City or Location
            </label>
            <div className="flex gap-2">
              <input
                id="ob-city"
                type="text"
                value={cityQuery}
                onChange={(e) => {
                  setCityQuery(e.target.value);
                  setForm({ ...form, city: e.target.value });
                }}
                placeholder="Search city or village..."
                className="flex-1 rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              />
              <button
                type="button"
                onClick={handleCitySearch}
                disabled={searching}
                className="inline-flex items-center gap-1.5 rounded-full neu-btn-soft px-4 py-2 text-xs font-semibold text-[#1D4ED8]"
              >
                <Search className="w-3.5 h-3.5" />
                {searching ? 'Searching...' : 'Find'}
              </button>
            </div>
            {cityResults.length > 0 && (
              <div className="mt-2 rounded-2xl neu-inset p-1.5 space-y-1 max-h-40 overflow-y-auto">
                {cityResults.map((loc) => (
                  <button
                    key={`${loc.latitude}-${loc.longitude}`}
                    type="button"
                    onClick={() => {
                      setForm({
                        ...form,
                        city: loc.name,
                        latitude: loc.latitude,
                        longitude: loc.longitude,
                      });
                      setCityQuery(loc.name);
                      setCityResults([]);
                    }}
                    className="w-full text-left px-3 py-2 rounded-xl text-xs hover:bg-[#ECF0F3] transition"
                  >
                    <span className="font-semibold text-[#172554]">{loc.name}</span>{' '}
                    <span className="text-[#64748B]">— {loc.display_name}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label htmlFor="ob-family" className="block text-xs font-semibold text-[#172554] mb-1">
                Family Size
              </label>
              <input
                id="ob-family"
                type="number"
                min={1}
                max={25}
                value={form.family_size}
                onChange={(e) => setForm({ ...form, family_size: e.target.value })}
                placeholder="e.g., 4"
                className="w-full rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="ob-occ" className="block text-xs font-semibold text-[#172554] mb-1">
                Occupation / Daily Activity
              </label>
              <input
                id="ob-occ"
                type="text"
                value={form.occupation}
                onChange={(e) => setForm({ ...form, occupation: e.target.value })}
                placeholder="e.g., Student, Office, Fieldwork"
                className="w-full rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="ob-ex" className="block text-xs font-semibold text-[#172554] mb-1">
                Outdoor Exercise Habit
              </label>
              <input
                id="ob-ex"
                type="text"
                value={form.outdoor_exercise_habits}
                onChange={(e) => setForm({ ...form, outdoor_exercise_habits: e.target.value })}
                placeholder="e.g., Morning run 30m"
                className="w-full rounded-full neu-input px-4 py-2 text-sm text-[#1E293B]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={form.has_children}
                onChange={(e) => setForm({ ...form, has_children: e.target.checked })}
                className="rounded text-[#1D4ED8]"
              />
              Children in household
            </label>
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={form.has_elderly}
                onChange={(e) => setForm({ ...form, has_elderly: e.target.checked })}
                className="rounded text-[#1D4ED8]"
              />
              Elderly family members
            </label>
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={form.has_air_purifier}
                onChange={(e) => setForm({ ...form, has_air_purifier: e.target.checked })}
                className="rounded text-[#1D4ED8]"
              />
              Indoor air purifier available
            </label>
          </div>

          <div>
            <p className="text-xs font-semibold text-[#172554] mb-2">
              Transportation Preferences
            </p>
            <div className="flex flex-wrap gap-2">
              {TRANSPORT_OPTIONS.map((opt) => {
                const active = form.transport_preferences.includes(opt);
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => toggleItem('transport_preferences', opt)}
                    className={`inline-flex items-center gap-1 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                      active
                        ? 'neu-btn-primary text-white'
                        : 'neu-btn-soft text-[#64748B]'
                    }`}
                  >
                    {active && <Check className="w-3 h-3" />}
                    {opt}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <p className="text-xs font-semibold text-[#172554] mb-2">
              Main Environmental Concerns
            </p>
            <div className="flex flex-wrap gap-2">
              {CONCERN_OPTIONS.map((opt) => {
                const active = form.environmental_concerns.includes(opt);
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => toggleItem('environmental_concerns', opt)}
                    className={`inline-flex items-center gap-1 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                      active
                        ? 'neu-btn-primary text-white font-semibold'
                        : 'neu-btn-soft text-[#64748B]'
                    }`}
                  >
                    {active && <Check className="w-3 h-3" />}
                    {opt}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="pt-3 flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={completeGuestOnboarding}
              className="rounded-full neu-btn-soft px-5 py-2.5 text-sm font-medium text-[#64748B] hover:text-[#172554]"
            >
              Continue as Guest
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-full neu-btn-primary px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
            >
              {saving ? 'Saving Profile...' : 'Save Preferences'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

