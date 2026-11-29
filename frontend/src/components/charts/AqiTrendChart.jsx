import React, { useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { formatHourLabel } from '../../utils/aqi';

export default function AqiTrendChart({ forecast, standardLabel }) {
  const [view, setView] = useState('aqi');

  const data = (forecast?.hourly || []).map((pt) => ({
    hour: formatHourLabel(pt.time),
    AQI: pt.active_aqi,
    PM25: pt.pm2_5,
    PM10: pt.pm10,
    Temp: pt.temperature_c,
    Wind: pt.wind_speed_kmh,
  }));

  if (data.length === 0) {
    return (
      <div className="rounded-3xl neu-panel p-6 text-center text-sm text-[#475569]">
        Hourly forecast data is currently unavailable for charting.
      </div>
    );
  }

  return (
    <div className="rounded-3xl neu-panel p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h3 className="text-base font-bold text-[#172554]">
            24-Hour Air Quality & Weather Trends
          </h3>
          <p className="text-xs text-[#475569]">
            Source: {forecast?.data_source || 'Live Hourly Forecast'} · Scale: {standardLabel}
          </p>
        </div>

        <div className="inline-flex rounded-xl neu-inset p-1 text-xs">
          <button
            type="button"
            onClick={() => setView('aqi')}
            className={`px-3 py-1 rounded-lg font-medium transition ${
              view === 'aqi' ? 'bg-[#1D4ED8] text-white' : 'text-[#64748B] hover:text-[#172554]'
            }`}
          >
            AQI Trend
          </button>
          <button
            type="button"
            onClick={() => setView('pm')}
            className={`px-3 py-1 rounded-lg font-medium transition ${
              view === 'pm' ? 'bg-[#1D4ED8] text-white' : 'text-[#64748B] hover:text-[#172554]'
            }`}
          >
            PM2.5 & PM10
          </button>
          <button
            type="button"
            onClick={() => setView('weather')}
            className={`px-3 py-1 rounded-lg font-medium transition ${
              view === 'weather' ? 'bg-[#1D4ED8] text-white' : 'text-[#64748B] hover:text-[#172554]'
            }`}
          >
            AQI vs Wind/Temp
          </button>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%" minWidth={1} minHeight={200}>
          {view === 'aqi' ? (
            <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#38BDF8" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#38BDF8" stopOpacity={0.04} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#E0F2FE" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
              <Tooltip />
              <Area
                type="monotone"
                dataKey="AQI"
                name={standardLabel}
                stroke="#1D4ED8"
                strokeWidth={2.5}
                fillOpacity={1}
                fill="url(#aqiGradient)"
              />
            </AreaChart>
          ) : view === 'pm' ? (
            <LineChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E0F2FE" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748B' }} unit=" µg" />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="PM25"
                name="PM2.5 (µg/m³)"
                stroke="#1D4ED8"
                strokeWidth={2.2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="PM10"
                name="PM10 (µg/m³)"
                stroke="#38BDF8"
                strokeWidth={2.2}
                dot={false}
              />
            </LineChart>
          ) : (
            <LineChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E0F2FE" />
              <XAxis dataKey="hour" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="AQI"
                name={standardLabel}
                stroke="#1D4ED8"
                strokeWidth={2.2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="Wind"
                name="Wind (km/h)"
                stroke="#16A34A"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="Temp"
                name="Temp (°C)"
                stroke="#F59E0B"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}

