import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Thermometer,
  Droplets,
  Wind,
  Compass,
  RefreshCw,
  Sparkles,
  MessageCircle,
  MapPin,
  Clock,
} from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import MascotBadge from '../components/common/MascotBadge';
import AqiBadge from '../components/common/AqiBadge';
import AqiGaugeRing from '../components/common/AqiGaugeRing';
import PollutantPillMeters from '../components/common/PollutantPillMeters';
import LoadingCloud from '../components/common/LoadingCloud';
import ErrorState from '../components/common/ErrorState';
import AqiTrendChart from '../components/charts/AqiTrendChart';
import { formatTimestamp } from '../utils/aqi';

export default function DashboardPage() {
  const {
    selectedLocation,
    aqiStandard,
    profile,
    airQuality,
    weather,
    forecast,
    recommendations,
    recsLoading,
    refreshRecommendations,
    envLoading,
    envError,
    refreshEnvironmentalData,
  } = useSafeSky();

  useEffect(() => {
    if (airQuality && !recommendations && !recsLoading) {
      refreshRecommendations();
    }
  }, [airQuality, recommendations, recsLoading, refreshRecommendations]);

  const activeCls = airQuality?.active_classification;
  const todayFormatted = new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <section className="rounded-3xl sky-banner-bg text-white p-6 sm:p-8 shadow-cloud flex flex-col md:flex-row items-center justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-wider text-sky-100">
            {todayFormatted} · {selectedLocation?.name}
          </p>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            Good morning! Welcome to SafeSky.
          </h1>
          <p className="text-sm sm:text-base text-sky-50/95 leading-relaxed">
            {profile?.display_name && profile.display_name !== 'Guest Explorer'
              ? `Here is the live environmental snapshot for ${profile.display_name} in ${selectedLocation?.name}.`
              : `Viewing live air quality and weather intelligence for ${selectedLocation?.name}.`}
          </p>
          <div className="pt-2 flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={() => {
                refreshEnvironmentalData();
                refreshRecommendations();
              }}
              className="inline-flex items-center gap-1.5 rounded-xl bg-white/20 hover:bg-white/30 backdrop-blur-sm px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh Live Data
            </button>
            <Link
              to="/explorer"
              className="inline-flex items-center gap-1.5 rounded-xl bg-white text-[#172554] hover:bg-sky-50 px-3.5 py-2 text-xs font-semibold transition"
            >
              <MapPin className="w-3.5 h-3.5 text-[#1D4ED8]" />
              Change Location
            </Link>
            <Link
              to="/assistant"
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#1D4ED8] text-white hover:bg-blue-800 px-3.5 py-2 text-xs font-semibold transition"
            >
              <MessageCircle className="w-3.5 h-3.5" />
              Ask SafeSky AI
            </Link>
          </div>
        </div>
        <div className="shrink-0 bg-[#ECF0F3] rounded-3xl p-4 shadow-[8px_8px_18px_rgba(23,37,84,0.22),-5px_-5px_12px_rgba(255,255,255,0.45)]">
          <MascotBadge size="lg" animate alt="SafeSky AI Mascot" />
        </div>
      </section>

      {envLoading && !airQuality ? (
        <LoadingCloud message={`Fetching live air quality & weather for ${selectedLocation?.name}...`} />
      ) : envError ? (
        <ErrorState
          title="Could not load environmental readings"
          message={envError}
          onRetry={() => refreshEnvironmentalData()}
        />
      ) : (
        <>
          {/* Current AQI & Weather Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Air Quality Card */}
            <section
              aria-label="Current air quality"
              className="lg:col-span-7 rounded-3xl neu-panel p-6 space-y-5"
            >
              <div className="flex flex-col sm:flex-row items-center justify-between gap-6">
                <AqiGaugeRing
                  classification={activeCls}
                  pollutants={airQuality?.pollutants}
                />

                <div className="flex-1 space-y-2.5 text-center sm:text-left">
                  <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2 text-xs font-semibold text-[#475569] uppercase tracking-wider">
                    <span>Current Air Quality</span>
                    <AqiBadge classification={activeCls} compact />
                  </div>

                  <p className="text-sm text-[#1E293B] leading-relaxed line-clamp-2 max-w-md mx-auto sm:mx-0">
                    {recommendations?.interpretation ||
                      activeCls?.health_guidance ||
                      'Air quality summary is loading.'}
                  </p>

                  <p className="flex flex-wrap items-center justify-center sm:justify-start gap-x-3 gap-y-1 text-xs text-[#64748B]">
                    {activeCls?.dominant_pollutant && (
                      <span>
                        Primary driver: <strong className="text-[#172554]">{activeCls.dominant_pollutant}</strong>
                      </span>
                    )}
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-[#1D4ED8]" aria-hidden="true" />
                      {formatTimestamp(airQuality?.last_updated)}
                    </span>
                  </p>
                </div>
              </div>

              {/* Tactile Neumorphic Vertical Pollutant Pill Meters */}
              <PollutantPillMeters pollutants={airQuality?.pollutants} />
            </section>

            {/* Weather Card */}
            <section
              aria-label="Current weather conditions"
              className="lg:col-span-5 rounded-3xl neu-panel p-6 flex flex-col justify-between space-y-5"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                    Current Weather
                  </span>
                  <span className="text-xs text-[#64748B]">
                    {weather?.data_source || 'Live Weather Feed'}
                  </span>
                </div>

                <div className="mt-3 flex items-center justify-between">
                  <div>
                    <p className="text-4xl font-extrabold text-[#172554]">
                      {weather?.temperature_c != null ? `${weather.temperature_c}°C` : '--'}
                    </p>
                    <p className="text-sm font-medium text-[#1D4ED8] mt-1">
                      {weather?.weather_condition || 'Unavailable'}
                    </p>
                  </div>
                  <div className="w-14 h-14 rounded-2xl bg-[#E0F2FE] flex items-center justify-center text-[#1D4ED8]">
                    <Thermometer className="w-7 h-7" aria-hidden="true" />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3.5">
                <div className="rounded-2xl neu-inset p-3.5">
                  <div className="flex items-center gap-1.5 text-xs text-[#475569] font-medium">
                    <Droplets className="w-4 h-4 text-[#0284C7]" />
                    Humidity
                  </div>
                  <p className="mt-1 text-xl font-bold text-[#172554]">
                    {weather?.humidity_percent != null ? `${weather.humidity_percent}%` : 'N/A'}
                  </p>
                </div>

                <div className="rounded-2xl neu-inset p-3.5">
                  <div className="flex items-center gap-1.5 text-xs text-[#475569] font-medium">
                    <Wind className="w-4 h-4 text-[#0284C7]" />
                    Wind Speed
                  </div>
                  <p className="mt-1 text-xl font-bold text-[#172554]">
                    {weather?.wind_speed_kmh != null ? `${weather.wind_speed_kmh} km/h` : 'N/A'}
                  </p>
                </div>

                <div className="rounded-2xl neu-inset p-3.5">
                  <div className="flex items-center gap-1.5 text-xs text-[#475569] font-medium">
                    <Compass className="w-4 h-4 text-[#0284C7]" />
                    Wind Direction
                  </div>
                  <p className="mt-1 text-xl font-bold text-[#172554]">
                    {weather?.wind_direction_cardinal || 'N/A'}{' '}
                    {weather?.wind_direction_deg != null && (
                      <span className="text-xs font-normal text-[#475569]">
                        ({weather.wind_direction_deg}°)
                      </span>
                    )}
                  </p>
                </div>

                <div className="rounded-2xl neu-inset p-3.5">
                  <div className="flex items-center gap-1.5 text-xs text-[#64748B] font-medium">
                    <Thermometer className="w-4 h-4 text-[#38BDF8]" />
                    Feels Like
                  </div>
                  <p className="mt-1 text-xl font-bold text-[#172554]">
                    {weather?.apparent_temperature_c != null
                      ? `${weather.apparent_temperature_c}°C`
                      : 'N/A'}
                  </p>
                </div>
              </div>

              <p className="text-xs text-[#64748B]">
                Weather updated: {formatTimestamp(weather?.last_updated)}
              </p>
            </section>
          </div>

          {/* Trends Chart */}
          <AqiTrendChart
            forecast={forecast}
            standardLabel={activeCls?.standard_label || aqiStandard}
          />

          {/* Personalized AI Action Cards */}
          <section aria-label="Personalized recommendations" className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-[#172554] flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-[#1D4ED8]" aria-hidden="true" />
                  Personalized Action Cards
                </h2>
                <p className="text-xs text-[#64748B]">
                  Dynamically generated from live environmental conditions and your profile.
                </p>
              </div>
              <button
                type="button"
                onClick={() => refreshRecommendations(null, null, true)}
                disabled={recsLoading}
                className="inline-flex items-center gap-1.5 rounded-xl neu-btn-soft px-3.5 py-2 text-xs font-semibold text-[#1D4ED8] disabled:opacity-60"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${recsLoading ? 'animate-spin' : ''}`} />
                {recsLoading ? 'Analyzing...' : 'Refresh AI Insights'}
              </button>
            </div>

            {recsLoading ? (
              <LoadingCloud message="SafeSky AI is analyzing your air quality and lifestyle..." />
            ) : recommendations?.cards?.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                {recommendations.cards.map((card, idx) => (
                  <article
                    key={`${card.category}-${idx}`}
                    className="rounded-3xl neu-card p-5 flex flex-col justify-between gap-3"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-2">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-[#1D4ED8] bg-[#E0F2FE] px-2.5 py-0.5 rounded-full">
                          {card.category}
                        </span>
                        <span
                          className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                            card.priority === 'high'
                              ? 'bg-red-100 text-red-800'
                              : card.priority === 'moderate'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {card.priority} priority
                        </span>
                      </div>
                      <h3 className="text-base font-bold text-[#172554]">{card.title}</h3>
                      <p className="mt-1.5 text-sm text-[#172554] leading-relaxed">{card.action}</p>
                    </div>
                    <div className="pt-3 border-t border-sky-50 text-xs text-[#64748B] space-y-1">
                      <p>
                        <strong>Why:</strong> {card.reason}
                      </p>
                      <p>
                        <strong>Precaution:</strong> {card.precaution}
                      </p>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <div className="rounded-3xl neu-panel p-5 flex items-center gap-4">
                <MascotBadge size="sm" />
                <div className="text-sm text-[#64748B]">
                  {recommendations?.ai_available === false ? (
                    <p>
                      Personalized AI action cards are temporarily unavailable right now. Live air
                      quality and weather readings above remain active.
                    </p>
                  ) : (
                    <p>Click “Refresh AI Insights” to generate personalized recommendations for {selectedLocation?.name}.</p>
                  )}
                </div>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

