import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';

export default function ImpactChart({ result }) {
  if (!result) return null;

  const data = [
    {
      period: 'Daily',
      Baseline: result.baseline_emissions_kg.daily,
      Alternative: result.alternative_emissions_kg.daily,
      Avoided: result.avoided_emissions_kg.daily,
    },
    {
      period: 'Weekly',
      Baseline: result.baseline_emissions_kg.weekly,
      Alternative: result.alternative_emissions_kg.weekly,
      Avoided: result.avoided_emissions_kg.weekly,
    },
    {
      period: 'Monthly',
      Baseline: result.baseline_emissions_kg.monthly,
      Alternative: result.alternative_emissions_kg.monthly,
      Avoided: result.avoided_emissions_kg.monthly,
    },
  ];

  return (
    <div className="rounded-3xl neu-panel p-5">
      <h3 className="text-base font-bold text-[#172554] mb-1">
        Estimated CO₂e Comparison (kg CO₂e)
      </h3>
      <p className="text-xs text-[#64748B] mb-4">
        Calculated from documented DEFRA/DESNZ & US EPA emission factors.
      </p>
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={200}>
          <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E0F2FE" />
            <XAxis dataKey="period" tick={{ fontSize: 12, fill: '#172554' }} />
            <YAxis tick={{ fontSize: 11, fill: '#64748B' }} unit=" kg" />
            <Tooltip />
            <Legend />
            <Bar dataKey="Baseline" fill="#64748B" radius={[6, 6, 0, 0]} />
            <Bar dataKey="Alternative" fill="#38BDF8" radius={[6, 6, 0, 0]} />
            <Bar dataKey="Avoided" fill="#16A34A" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

