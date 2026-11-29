import React, { useState } from 'react';
import { Home, Sparkles, ShieldCheck, AlertTriangle, Check, Flower2 } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import LoadingCloud from '../components/common/LoadingCloud';
import ErrorState from '../components/common/ErrorState';

const INDOOR_TOPICS = [
  'Cooking fumes & gas stove',
  'Outdoor traffic / dust infiltration',
  'Incense, candles, or smoke',
  'Dampness / high humidity / mold risk',
  'Pet dander & soft furnishings',
  'New paint / cleaning VOCs',
];

const PRODUCT_BASELINE_GUIDE = [
  {
    category: 'True HEPA Air Purifiers',
    what_it_does: 'Captures fine airborne particulate matter (PM2.5, dust, pollen, smoke) via mechanical filtration.',
    who_benefits: 'Households near traffic, wildfire/smoke events, or with children, older adults, or respiratory sensitivities.',
    important_specifications: 'Look for Clean Air Delivery Rate (CADR) matched to room area, True HEPA (H13/H14) filtration, and optional activated carbon for odors/VOCs.',
    how_to_choose: 'Match CADR (in m³/h or CFM) to deliver at least 4–5 air changes per hour in the target room; verify noise levels for bedrooms.',
    usage_instructions: 'Place with unobstructed airflow away from walls, close exterior windows when outdoor AQI is elevated, and run continuously on low/auto.',
    maintenance_requirements: 'Vacuum pre-filters monthly; replace HEPA and carbon cartridges per manufacturer airflow hours or pressure-drop guidance.',
    safety_precautions: 'Avoid air cleaners that intentionally emit ozone or unverified ionizers.',
    limitations: 'Does not remove carbon monoxide or replace fresh air oxygen exchange; effective per closed room.',
  },
  {
    category: 'Certified Respiratory Protective Masks',
    what_it_does: 'Filters fine particulate matter (PM2.5) during unavoidable outdoor exposure when AQI is elevated.',
    who_benefits: 'Commuters, outdoor workers, and sensitive individuals when outdoor particulate levels spike.',
    important_specifications: 'Look for recognized particulate filtration certifications (such as NIOSH N95, EN 149 FFP2, or verified GB2626 KN95) and an adjustable nose bridge.',
    how_to_choose: 'Prioritize facial seal and fit over appearance; cloth or loose surgical masks allow substantial edge leakage for PM2.5.',
    usage_instructions: 'Perform a seal check around the nose and cheeks; replace disposable respirators when soiled, damp, or breathing resistance rises.',
    maintenance_requirements: 'Store dry between short uses if reusable per guidance; never wash electrostatic melt-blown filter media.',
    safety_precautions: 'Individuals with severe heart or lung conditions should consult a clinician before wearing tight-fitting respirators during exertion.',
    limitations: 'Particulate respirators do not filter toxic gases (like CO or high NO₂) unless specialized gas cartridges are used.',
  },
  {
    category: 'Indoor Air Quality Monitors',
    what_it_does: 'Measures indoor PM2.5, CO₂, temperature, and relative humidity to show when ventilation or filtration is needed.',
    who_benefits: 'Families wanting objective feedback on cooking spikes, ventilation adequacy, and purifier effectiveness.',
    important_specifications: 'Laser-scattering PM2.5 sensor, NDIR CO₂ sensor, and calibrated hygrometer (target 40–60% RH).',
    how_to_choose: 'Look for transparent sensor specifications and clear real-time readouts rather than opaque "air score" icons.',
    usage_instructions: 'Place at breathing height away from direct stove steam or open window drafts.',
    maintenance_requirements: 'Keep sensor inlets dust-free and perform periodic baseline calibration outdoors if supported by the device.',
    safety_precautions: 'Indoor PM/CO₂ monitors are NOT replacements for certified standalone Carbon Monoxide (CO) alarms.',
    limitations: 'Consumer optical sensors estimate particle mass and can read higher under very high humidity/steam.',
  },
];

export default function IndoorAdvisorPage() {
  const { sessionId, selectedLocation, aqiStandard, profile } = useSafeSky();
  const [roomDescription, setRoomDescription] = useState(
    '2-bedroom apartment near a main road, daily gas-stove cooking, windows open in the morning.'
  );
  const [sources, setSources] = useState(['Cooking fumes & gas stove', 'Outdoor traffic / dust infiltration']);
  const [hasPurifier, setHasPurifier] = useState(profile?.has_air_purifier ?? false);
  const [humidityIssue, setHumidityIssue] = useState('unknown');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const toggleSource = (src) => {
    setSources((prev) => (prev.includes(src) ? prev.filter((s) => s !== src) : [...prev, src]));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await safeSkyApi.getIndoorAdvice({
        session_id: sessionId,
        latitude: selectedLocation?.latitude,
        longitude: selectedLocation?.longitude,
        location_name: selectedLocation?.name,
        aqi_standard: aqiStandard,
        room_description: roomDescription,
        pollution_sources: sources,
        has_air_purifier: hasPurifier,
        humidity_issue: humidityIssue,
      });
      setResult(res);
      if (!res.ai_available && res.error_detail) {
        setError(res.error_detail);
      }
    } catch (err) {
      setError(extractApiError(err, 'Unable to generate indoor air guidance.'));
    } finally {
      setLoading(false);
    }
  };

  const productCategories =
    result?.advice?.recommended_product_categories?.length > 0
      ? result.advice.recommended_product_categories
      : PRODUCT_BASELINE_GUIDE;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172554] flex items-center gap-2">
          <Home className="w-6 h-6 text-[#1D4ED8]" />
          Indoor Air Advisor
        </h1>
        <p className="text-sm text-[#64748B] mt-1">
          Describe your indoor space to receive personalized ventilation, filtration, cooking,
          humidity, and unbiased air-product category guidance.
        </p>
      </div>

      {/* Indoor Environment Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-3xl neu-panel p-6 space-y-5"
      >
        <div>
          <label htmlFor="indoor-desc" className="block text-xs font-semibold text-[#172554] mb-1.5">
            Describe Your Indoor Environment
          </label>
          <textarea
            id="indoor-desc"
            rows={3}
            required
            value={roomDescription}
            onChange={(e) => setRoomDescription(e.target.value)}
            placeholder="Describe room layout, ventilation, nearby roads, cooking habits, or dust issues..."
            className="w-full rounded-xl neu-input px-4 py-2.5 text-sm"
          />
        </div>

        <div>
          <p className="text-xs font-semibold text-[#172554] mb-2">
            Indoor Pollution & Moisture Factors
          </p>
          <div className="flex flex-wrap gap-2">
            {INDOOR_TOPICS.map((topic) => {
              const active = sources.includes(topic);
              return (
                <button
                  key={topic}
                  type="button"
                  onClick={() => toggleSource(topic)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'neu-btn-primary text-white'
                      : 'neu-btn-soft text-[#475569]'
                  }`}
                >
                  {active && <Check className="w-3.5 h-3.5" />}
                  {topic}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <label className="flex items-center gap-2.5 rounded-2xl neu-inset p-3.5 text-xs font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={hasPurifier}
              onChange={(e) => setHasPurifier(e.target.checked)}
              className="rounded text-[#1D4ED8]"
            />
            I currently have a HEPA air purifier
          </label>

          <div className="flex items-center gap-3">
            <label htmlFor="humidity-sel" className="text-xs font-semibold text-[#172554]">
              Humidity:
            </label>
            <select
              id="humidity-sel"
              value={humidityIssue}
              onChange={(e) => setHumidityIssue(e.target.value)}
              className="flex-1 rounded-full neu-input px-4 py-2 text-xs"
            >
              <option value="unknown">Unknown / Normal</option>
              <option value="humid">Feels damp / humid (&gt;60%)</option>
              <option value="dry">Feels dry (&lt;35%)</option>
              <option value="normal">Balanced (40–60%)</option>
            </select>
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-[#1D4ED8] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 transition disabled:opacity-60"
        >
          <Sparkles className="w-4 h-4" />
          {loading ? 'Analyzing Indoor Air...' : 'Generate Indoor Air Plan'}
        </button>
      </form>

      {loading && <LoadingCloud message="Evaluating outdoor vs. indoor air exchange..." />}
      {error && <ErrorState title="Indoor Advisor Notice" message={error} />}

      {!loading && result?.advice && (
        <div className="space-y-5">
          <div className="rounded-3xl neu-panel p-6 space-y-3">
            <h2 className="text-lg font-bold text-[#172554]">Personalized Indoor Assessment</h2>
            <p className="text-sm text-[#172554] leading-relaxed">{result.advice.summary}</p>
            <div className="rounded-2xl neu-inset p-4 text-sm">
              <p className="font-semibold text-[#1D4ED8] mb-1">Ventilation vs. Outdoor Air</p>
              <p className="text-[#172554]">{result.advice.ventilation_guidance}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {result.advice.actions.map((item, idx) => (
              <article
                key={idx}
                className="rounded-3xl neu-card p-5 space-y-2 text-xs"
              >
                <h3 className="text-sm font-bold text-[#1D4ED8]">{item.topic}</h3>
                <p className="text-sm text-[#172554]">{item.recommendation}</p>
                <p className="text-[#64748B]">
                  <strong>Why it helps:</strong> {item.why_it_helps}
                </p>
                <p className="text-amber-900 bg-amber-50 border border-amber-200 rounded-lg p-2">
                  <strong>Precaution:</strong> {item.precaution}
                </p>
              </article>
            ))}
          </div>

          <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 flex items-start gap-3">
            <Flower2 className="w-5 h-5 text-emerald-700 shrink-0 mt-0.5" />
            <div className="text-sm text-emerald-950">
              <p className="font-bold">Indoor Plants: Facts & Limitations</p>
              <p className="mt-1">{result.advice.plant_limitations_note}</p>
            </div>
          </div>
        </div>
      )}

      {/* Always-accessible Unbiased Product Category Guidance */}
      <section aria-label="Recommended Air Quality Products" className="space-y-4 pt-2">
        <div>
          <h2 className="text-xl font-bold text-[#172554] flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#1D4ED8]" />
            Recommended Air Quality Products
          </h2>
          <p className="text-xs text-[#64748B] mt-1">
            Objective buying criteria and safety guidance by category—no sponsored brands,
            fabricated ratings, or invented prices.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5">
          {productCategories.map((prod, idx) => (
            <article
              key={`${prod.category}-${idx}`}
              className="rounded-3xl neu-panel p-6 space-y-3"
            >
              <h3 className="text-lg font-bold text-[#1D4ED8]">{prod.category}</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs leading-relaxed">
                <p>
                  <strong className="text-[#172554]">1. What it does:</strong> {prod.what_it_does}
                </p>
                <p>
                  <strong className="text-[#172554]">2. Who may benefit:</strong> {prod.who_benefits}
                </p>
                <p>
                  <strong className="text-[#172554]">3. Important specifications:</strong>{' '}
                  {prod.important_specifications}
                </p>
                <p>
                  <strong className="text-[#172554]">4. How to choose:</strong> {prod.how_to_choose}
                </p>
                <p>
                  <strong className="text-[#172554]">5. Usage instructions:</strong>{' '}
                  {prod.usage_instructions}
                </p>
                <p>
                  <strong className="text-[#172554]">6. Maintenance requirements:</strong>{' '}
                  {prod.maintenance_requirements}
                </p>
                <p className="bg-amber-50 border border-amber-200 rounded-xl p-3 text-amber-900 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>
                    <strong>7. Safety precautions:</strong> {prod.safety_precautions}
                  </span>
                </p>
                <p className="neu-inset rounded-2xl p-3 text-[#172554]">
                  <strong>8. Limitations:</strong> {prod.limitations}
                </p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

