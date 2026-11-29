import React, { useEffect, useState } from 'react';
import { UserCog, History, CheckCircle2, MapPin, Users, Wind } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import { formatTimestamp } from '../utils/aqi';

export default function ProfilePage() {
  const {
    sessionId,
    profile,
    saveUserProfile,
    setShowOnboarding,
    aqiStandard,
    setAqiStandard,
    selectedLocation,
  } = useSafeSky();

  const [history, setHistory] = useState(null);
  const [name, setName] = useState(profile?.display_name || '');
  const [occupation, setOccupation] = useState(profile?.occupation || '');
  const [familySize, setFamilySize] = useState(profile?.family_size || '');
  const [hasChildren, setHasChildren] = useState(profile?.has_children ?? false);
  const [hasElderly, setHasElderly] = useState(profile?.has_elderly ?? false);
  const [hasPurifier, setHasPurifier] = useState(profile?.has_air_purifier ?? false);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);

  useEffect(() => {
    if (profile) {
      setName(profile.display_name || '');
      setOccupation(profile.occupation || '');
      setFamilySize(profile.family_size || '');
      setHasChildren(Boolean(profile.has_children));
      setHasElderly(Boolean(profile.has_elderly));
      setHasPurifier(Boolean(profile.has_air_purifier));
    }
  }, [profile]);

  useEffect(() => {
    safeSkyApi
      .getHistory(sessionId, 15)
      .then(setHistory)
      .catch(() => {});
  }, [sessionId]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    try {
      await saveUserProfile({
        ...(profile || {}),
        is_guest: false,
        display_name: name.trim() || 'SafeSky User',
        occupation: occupation.trim() || null,
        family_size: familySize ? Number(familySize) : null,
        has_children: hasChildren,
        has_elderly: hasElderly,
        has_air_purifier: hasPurifier,
        aqi_standard: aqiStandard,
      });
      setStatusMsg({ type: 'ok', text: 'Profile preferences saved.' });
    } catch (err) {
      setStatusMsg({ type: 'err', text: extractApiError(err, 'Failed to save profile.') });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172554] flex items-center gap-2">
            <UserCog className="w-6 h-6 text-[#1D4ED8]" />
            User Profile & Settings
          </h1>
          <p className="text-sm text-[#64748B] mt-1">
            Manage your household profile, preferred AQI scale, and recent activity.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowOnboarding(true)}
          className="rounded-full neu-btn-soft px-4 py-2 text-xs font-semibold text-[#1D4ED8]"
        >
          Update Lifestyle Questionnaire
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form
          onSubmit={handleSave}
          className="lg:col-span-7 rounded-3xl neu-panel p-6 space-y-5"
        >
          <h2 className="text-base font-bold text-[#172554]">Household & Preferences</h2>

          {statusMsg && (
            <div
              role="status"
              className={`rounded-2xl neu-inset p-3 text-xs flex items-center gap-2 ${
                statusMsg.type === 'ok' ? 'text-emerald-700' : 'text-red-700'
              }`}
            >
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              {statusMsg.text}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="prof-name" className="block text-xs font-semibold text-[#172554] mb-1.5">
                Display Name
              </label>
              <input
                id="prof-name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
                className="w-full rounded-full neu-input px-4 py-2.5 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="prof-occ" className="block text-xs font-semibold text-[#172554] mb-1.5">
                Occupation / Daily Pattern
              </label>
              <input
                id="prof-occ"
                type="text"
                value={occupation}
                onChange={(e) => setOccupation(e.target.value)}
                placeholder="e.g., Student, Office, Outdoor"
                className="w-full rounded-full neu-input px-4 py-2.5 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="prof-fam" className="block text-xs font-semibold text-[#172554] mb-1.5">
                Family Size
              </label>
              <input
                id="prof-fam"
                type="number"
                min={1}
                max={25}
                value={familySize}
                onChange={(e) => setFamilySize(e.target.value)}
                placeholder="e.g., 4"
                className="w-full rounded-full neu-input px-4 py-2.5 text-sm text-[#1E293B]"
              />
            </div>

            <div>
              <label htmlFor="prof-std" className="block text-xs font-semibold text-[#172554] mb-1.5">
                AQI Classification Standard
              </label>
              <select
                id="prof-std"
                value={aqiStandard}
                onChange={(e) => setAqiStandard(e.target.value)}
                className="w-full rounded-full neu-input px-4 py-2.5 text-sm text-[#1E293B]"
              >
                <option value="US_AQI">US EPA AQI (0–500)</option>
                <option value="CPCB_AQI">Indian CPCB AQI (NAQI)</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer text-[#172554]">
              <input
                type="checkbox"
                checked={hasChildren}
                onChange={(e) => setHasChildren(e.target.checked)}
              />
              Children present
            </label>
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer text-[#172554]">
              <input
                type="checkbox"
                checked={hasElderly}
                onChange={(e) => setHasElderly(e.target.checked)}
              />
              Elderly present
            </label>
            <label className="flex items-center gap-2 rounded-2xl neu-inset p-3 text-xs font-medium cursor-pointer text-[#172554]">
              <input
                type="checkbox"
                checked={hasPurifier}
                onChange={(e) => setHasPurifier(e.target.checked)}
              />
              Air purifier at home
            </label>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="rounded-full neu-btn-primary px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {saving ? 'Saving...' : 'Save Settings'}
          </button>
        </form>

        {/* Clean Household & Personalization Overview */}
        <section className="lg:col-span-5 rounded-3xl neu-panel p-6 space-y-4">
          <h2 className="text-base font-bold text-[#172554] flex items-center gap-2">
            <Users className="w-4 h-4 text-[#1D4ED8]" />
            Personalization Summary
          </h2>

          <div className="space-y-3 text-xs">
            <div className="rounded-2xl neu-inset p-3.5 flex items-center justify-between gap-2">
              <span className="text-[#64748B] flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-[#1D4ED8]" />
                Active Location
              </span>
              <span className="font-semibold text-[#172554]">
                {profile?.city || selectedLocation?.name || 'Not set'}
              </span>
            </div>

            <div className="rounded-2xl neu-inset p-3.5 flex items-center justify-between gap-2">
              <span className="text-[#64748B] flex items-center gap-1.5">
                <Wind className="w-3.5 h-3.5 text-[#1D4ED8]" />
                Outdoor Exercise
              </span>
              <span className="font-semibold text-[#172554]">
                {profile?.outdoor_exercise_habits || 'Not specified'}
              </span>
            </div>

            <div className="rounded-2xl neu-inset p-3.5 space-y-1.5">
              <span className="text-[#64748B] block">Commute Preferences</span>
              {profile?.transport_preferences?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {profile.transport_preferences.map((t) => (
                    <span
                      key={t}
                      className="rounded-full neu-btn-soft px-2.5 py-0.5 text-[11px] font-medium text-[#1D4ED8]"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-[#172554] font-medium">None selected</span>
              )}
            </div>

            <div className="rounded-2xl neu-inset p-3.5 space-y-1.5">
              <span className="text-[#64748B] block">Environmental Priorities</span>
              {profile?.environmental_concerns?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {profile.environmental_concerns.map((c) => (
                    <span
                      key={c}
                      className="rounded-full neu-btn-soft px-2.5 py-0.5 text-[11px] font-medium text-[#172554]"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-[#172554] font-medium">General air wellness</span>
              )}
            </div>
          </div>
        </section>
      </div>

      {/* History */}
      <section className="rounded-3xl neu-panel p-6 space-y-4">
        <h2 className="text-base font-bold text-[#172554] flex items-center gap-2">
          <History className="w-4 h-4 text-[#1D4ED8]" />
          Recent Readings & Impact Activity
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
          <div>
            <h3 className="font-semibold text-[#172554] mb-2">Recent Location Readings</h3>
            {history?.pollution_history?.length > 0 ? (
              <div className="space-y-2">
                {history.pollution_history.slice(0, 5).map((r, i) => (
                  <div key={i} className="rounded-2xl neu-inset p-3 flex justify-between">
                    <div>
                      <p className="font-semibold text-[#172554]">{r.location_name}</p>
                      <p className="text-[#64748B]">
                        {r.aqi_standard} · {r.category} ({r.aqi_value ?? '--'})
                      </p>
                    </div>
                    <span className="text-[#64748B]">{formatTimestamp(r.recorded_at)}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[#64748B]">No pollution readings logged yet in this session.</p>
            )}
          </div>

          <div>
            <h3 className="font-semibold text-[#172554] mb-2">Logged Emission Comparisons</h3>
            {history?.user_activities?.length > 0 ? (
              <div className="space-y-2">
                {history.user_activities.slice(0, 5).map((a, i) => (
                  <div key={i} className="rounded-2xl neu-inset p-3 flex justify-between">
                    <div>
                      <p className="font-semibold text-[#172554]">
                        {a.inputs?.distance_km} km · {a.inputs?.alternative_mode}
                      </p>
                      <p className="text-[#16A34A] font-medium">
                        Avoided {a.avoided_emissions_kg?.daily} kg CO₂e/day
                      </p>
                    </div>
                    <span className="text-[#64748B]">{formatTimestamp(a.created_at)}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[#64748B]">No commute impact calculations saved yet.</p>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
