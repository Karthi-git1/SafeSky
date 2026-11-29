import React, { useState } from 'react';
import { BarChart3, Calculator, Info } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import ImpactChart from '../components/charts/ImpactChart';
import ErrorState from '../components/common/ErrorState';

const FUEL_OPTIONS_BY_VEHICLE = {
  car_small: ['petrol', 'diesel', 'hybrid', 'cng', 'electric'],
  car_suv: ['petrol', 'diesel', 'hybrid', 'cng', 'electric'],
  motorcycle: ['petrol', 'electric'],
};

export default function ImpactTrackerPage() {
  const { sessionId } = useSafeSky();
  const [form, setForm] = useState({
    distance_km: 18,
    vehicle_type: 'car_small',
    fuel_type: 'petrol',
    passengers: 1,
    alternative_mode: 'metro_rail',
    trips_per_week: 5,
    carpool_passengers: 3,
    save_activity: true,
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleVehicleChange = (veh) => {
    const allowedFuels = FUEL_OPTIONS_BY_VEHICLE[veh];
    setForm((prev) => ({
      ...prev,
      vehicle_type: veh,
      fuel_type: allowedFuels.includes(prev.fuel_type) ? prev.fuel_type : allowedFuels[0],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await safeSkyApi.calculateImpact({
        session_id: sessionId,
        distance_km: Number(form.distance_km),
        vehicle_type: form.vehicle_type,
        fuel_type: form.fuel_type,
        passengers: Number(form.passengers),
        alternative_mode: form.alternative_mode,
        trips_per_week: Number(form.trips_per_week),
        carpool_passengers: Number(form.carpool_passengers),
        save_activity: form.save_activity,
      });
      setResult(res);
    } catch (err) {
      setError(extractApiError(err, 'Unable to compute emission savings.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172554] flex items-center gap-2">
          <BarChart3 className="w-6 h-6 text-[#1D4ED8]" />
          Environmental Impact Tracker
        </h1>
        <p className="text-sm text-[#64748B] mt-1">
          Compare your current daily commute against lower-emission alternatives using verified
          backend calculations: <code className="font-mono text-xs">Avoided = Baseline − Alternative</code>.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-3xl neu-panel p-6 space-y-5"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label htmlFor="imp-dist" className="block text-xs font-semibold text-[#172554] mb-1">
              Daily Round-Trip Distance (km)
            </label>
            <input
              id="imp-dist"
              type="number"
              min={0.5}
              max={1000}
              step={0.5}
              required
              value={form.distance_km}
              onChange={(e) => setForm({ ...form, distance_km: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="imp-veh" className="block text-xs font-semibold text-[#172554] mb-1">
              Current Vehicle Type
            </label>
            <select
              id="imp-veh"
              value={form.vehicle_type}
              onChange={(e) => handleVehicleChange(e.target.value)}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            >
              <option value="car_small">Compact / Sedan Car</option>
              <option value="car_suv">SUV / Large Car</option>
              <option value="motorcycle">Motorcycle / Scooter</option>
            </select>
          </div>

          <div>
            <label htmlFor="imp-fuel" className="block text-xs font-semibold text-[#172554] mb-1">
              Fuel / Powertrain
            </label>
            <select
              id="imp-fuel"
              value={form.fuel_type}
              onChange={(e) => setForm({ ...form, fuel_type: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            >
              {FUEL_OPTIONS_BY_VEHICLE[form.vehicle_type].map((f) => (
                <option key={f} value={f}>
                  {f.toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="imp-pass" className="block text-xs font-semibold text-[#172554] mb-1">
              Current Occupants in Vehicle
            </label>
            <input
              id="imp-pass"
              type="number"
              min={1}
              max={8}
              value={form.passengers}
              onChange={(e) => setForm({ ...form, passengers: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="imp-alt" className="block text-xs font-semibold text-[#172554] mb-1">
              Alternative Transportation
            </label>
            <select
              id="imp-alt"
              value={form.alternative_mode}
              onChange={(e) => setForm({ ...form, alternative_mode: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            >
              <option value="metro_rail">Urban Metro / Light Rail</option>
              <option value="commuter_train">Commuter Train</option>
              <option value="electric_bus">Electric Transit Bus</option>
              <option value="public_bus">Public City Bus</option>
              <option value="carpool">Carpool (shared ride)</option>
              <option value="cycling">Cycling</option>
              <option value="e_bike">E-Bike</option>
              <option value="walking">Walking</option>
              <option value="remote_work">Remote Work (avoided trip)</option>
            </select>
          </div>

          <div>
            <label htmlFor="imp-days" className="block text-xs font-semibold text-[#172554] mb-1">
              Commute Days per Week
            </label>
            <input
              id="imp-days"
              type="number"
              min={1}
              max={7}
              value={form.trips_per_week}
              onChange={(e) => setForm({ ...form, trips_per_week: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            />
          </div>
        </div>

        {form.alternative_mode === 'carpool' && (
          <div className="max-w-xs">
            <label htmlFor="imp-cp" className="block text-xs font-semibold text-[#172554] mb-1">
              Carpool Total Passengers
            </label>
            <input
              id="imp-cp"
              type="number"
              min={2}
              max={7}
              value={form.carpool_passengers}
              onChange={(e) => setForm({ ...form, carpool_passengers: e.target.value })}
              className="w-full rounded-full neu-input px-4 py-2.5 text-sm"
            />
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-4">
          <label className="flex items-center gap-2 text-xs font-medium text-[#64748B] cursor-pointer">
            <input
              type="checkbox"
              checked={form.save_activity}
              onChange={(e) => setForm({ ...form, save_activity: e.target.checked })}
              className="rounded text-[#1D4ED8]"
            />
            Save this calculation to my SafeSky activity history
          </label>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-[#1D4ED8] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 transition disabled:opacity-60"
          >
            <Calculator className="w-4 h-4" />
            {loading ? 'Calculating...' : 'Calculate Avoided Emissions'}
          </button>
        </div>
      </form>

      {error && <ErrorState title="Calculation Error" message={error} />}

      {result && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
              <p className="text-xs font-semibold text-emerald-800">Daily CO₂e Avoided</p>
              <p className="text-3xl font-extrabold text-emerald-900 mt-1">
                {result.avoided_emissions_kg.daily} <span className="text-sm font-semibold">kg</span>
              </p>
              <p className="text-xs text-emerald-700 mt-1">
                {result.reduction_percentage}% lower than baseline
              </p>
            </div>
            <div className="rounded-3xl neu-card p-5">
              <p className="text-xs font-semibold text-[#475569]">Weekly CO₂e Avoided</p>
              <p className="text-3xl font-extrabold text-[#172554] mt-1">
                {result.avoided_emissions_kg.weekly} <span className="text-sm font-semibold">kg</span>
              </p>
              <p className="text-xs text-[#475569] mt-1">
                Based on {result.inputs.trips_per_week} day(s)/week
              </p>
            </div>
            <div className="rounded-3xl neu-card p-5">
              <p className="text-xs font-semibold text-[#475569]">Monthly CO₂e Avoided</p>
              <p className="text-3xl font-extrabold text-[#1D4ED8] mt-1">
                {result.avoided_emissions_kg.monthly} <span className="text-sm font-semibold">kg</span>
              </p>
              <p className="text-xs text-[#475569] mt-1">
                {result.saved_to_history ? 'Saved to activity log' : 'Not saved'}
              </p>
            </div>
          </div>

          <ImpactChart result={result} />

          <div className="rounded-3xl neu-panel p-5 space-y-3 text-xs">
            <h3 className="text-sm font-bold text-[#172554] flex items-center gap-1.5">
              <Info className="w-4 h-4 text-[#1D4ED8]" />
              Calculation Assumptions & Documented Sources
            </h3>
            <ul className="list-disc pl-5 space-y-1 text-[#64748B]">
              {result.assumptions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
            <p className="pt-2 border-t border-sky-100 text-[#172554]">
              <strong>Sources:</strong> {result.sources.join(' · ')}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

