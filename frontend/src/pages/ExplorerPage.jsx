import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, LocateFixed, MapPin, Sparkles, Navigation } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import AirQualityMap from '../components/map/AirQualityMap';
import AqiBadge from '../components/common/AqiBadge';
import LoadingCloud from '../components/common/LoadingCloud';
import ErrorState from '../components/common/ErrorState';
import { formatTimestamp } from '../utils/aqi';

export default function ExplorerPage() {
  const navigate = useNavigate();
  const {
    selectedLocation,
    setSelectedLocation,
    airQuality,
    weather,
    aqiStandard,
    envLoading,
    envError,
    detectCurrentLocation,
    sessionId,
  } = useSafeSky();

  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState(null);
  const [exploredPoints, setExploredPoints] = useState([]);
  const [aiNote, setAiNote] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const skipNextSearchRef = useRef(false);

  const runSearch = async (term) => {
    const trimmed = term.trim();
    if (trimmed.length < 2) {
      setResults([]);
      return;
    }
    setSearching(true);
    setSearchError(null);
    try {
      const res = await safeSkyApi.searchLocations(trimmed, 10);
      setResults(res);
      if (res.length === 0) {
        setSearchError(
          `No places matched "${trimmed}". Try adding the district or state (e.g. "Pavoorchatram, Tenkasi").`
        );
      }
    } catch (err) {
      setSearchError(extractApiError(err, 'Location search failed.'));
    } finally {
      setSearching(false);
    }
  };

  // Fast debounced search across cities, towns, and villages
  useEffect(() => {
    if (skipNextSearchRef.current) {
      skipNextSearchRef.current = false;
      return;
    }
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      return;
    }
    const timer = setTimeout(() => {
      runSearch(trimmed);
    }, 300);

    return () => clearTimeout(timer);
  }, [query]);

  // Keep list of real explored points with their live AQI
  useEffect(() => {
    if (selectedLocation && airQuality) {
      setExploredPoints((prev) => {
        const filtered = prev.filter(
          (p) =>
            Math.abs(p.latitude - selectedLocation.latitude) > 0.01 ||
            Math.abs(p.longitude - selectedLocation.longitude) > 0.01
        );
        return [
          {
            ...selectedLocation,
            active_classification: airQuality.active_classification,
          },
          ...filtered,
        ].slice(0, 8);
      });
    }
  }, [selectedLocation, airQuality]);

  const handleSelectSearchLocation = async (loc) => {
    skipNextSearchRef.current = true;
    setResults([]);
    setQuery(loc.name);
    setAiNote(null);
    await setSelectedLocation(loc);
  };

  const handleMapClick = async (lat, lon, existingLoc = null) => {
    setAiNote(null);
    if (existingLoc) {
      await setSelectedLocation(existingLoc);
      return;
    }
    try {
      const rev = await safeSkyApi.reverseGeocode(lat, lon);
      await setSelectedLocation(rev);
    } catch {
      await setSelectedLocation({
        name: `${lat.toFixed(3)}, ${lon.toFixed(3)}`,
        display_name: `Coordinates (${lat.toFixed(4)}, ${lon.toFixed(4)})`,
        latitude: lat,
        longitude: lon,
      });
    }
  };

  const handleAskAiForLocation = async () => {
    setAiLoading(true);
    try {
      const res = await safeSkyApi.getRecommendations({
        session_id: sessionId,
        latitude: selectedLocation.latitude,
        longitude: selectedLocation.longitude,
        location_name: selectedLocation.name,
        aqi_standard: aqiStandard,
      });
      setAiNote(res);
    } catch (err) {
      setAiNote({ ai_available: false, interpretation: extractApiError(err) });
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172554]">Air Quality Explorer</h1>
        <p className="text-sm text-[#64748B] mt-1">
          Search any city, town, or village, use your current location, or click directly on the map
          to inspect live air quality and weather.
        </p>
      </div>

      {/* Search & Geolocation Bar (single clean neumorphic layer) */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          runSearch(query);
        }}
        className="space-y-3"
      >
        <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
          <div className="relative flex-1">
            <Search
              className="w-4 h-4 text-[#475569] absolute left-4 top-1/2 -translate-y-1/2 pointer-events-none"
              aria-hidden="true"
            />
            <input
              type="search"
              aria-label="Search village, town, city or area"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search village, town, city, or district..."
              className="w-full rounded-full neu-input pl-11 pr-4 py-3 text-sm text-[#172554]"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-full neu-btn-soft px-5 py-3 text-sm font-semibold text-[#1D4ED8]"
          >
            <Search className="w-4 h-4" />
            Search
          </button>
          <button
            type="button"
            onClick={() => detectCurrentLocation().catch((e) => setSearchError(e.message))}
            className="inline-flex items-center justify-center gap-2 rounded-full neu-btn-primary px-5 py-3 text-sm font-semibold text-white"
          >
            <LocateFixed className="w-4 h-4" />
            Use Current Location
          </button>
        </div>

        {searching && <p className="text-xs text-[#475569] px-2">Searching places & villages...</p>}
        {searchError && <p className="text-xs text-amber-700 px-2">{searchError}</p>}

        {results.length > 0 && (
          <div className="rounded-3xl neu-panel p-2 space-y-1 max-h-72 overflow-y-auto">
            {results.map((loc) => (
              <button
                key={`${loc.latitude}-${loc.longitude}-${loc.display_name}`}
                type="button"
                onClick={() => handleSelectSearchLocation(loc)}
                className="w-full text-left px-4 py-2.5 rounded-2xl text-sm hover:bg-[#E2ECF8] transition flex items-start justify-between gap-3"
              >
                <div>
                  <span className="font-semibold text-[#172554]">{loc.name}</span>
                  <span className="block text-xs text-[#475569]">{loc.display_name}</span>
                </div>
                <span className="text-[11px] font-mono text-[#1D4ED8] shrink-0">
                  {loc.latitude.toFixed(2)}, {loc.longitude.toFixed(2)}
                </span>
              </button>
            ))}
          </div>
        )}
      </form>

      {/* Interactive Map + Location Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <AirQualityMap
            location={selectedLocation}
            airQuality={airQuality}
            weather={weather}
            onSelectCoords={handleMapClick}
            exploredPoints={exploredPoints}
          />
          <p className="mt-2 text-xs text-[#64748B]">
            Tip: Click anywhere on the map to check live air quality for that exact spot. Markers
            show only places you have inspected.
          </p>
        </div>

        <div className="lg:col-span-4 space-y-4">
          {envLoading ? (
            <LoadingCloud message="Loading coordinates data..." />
          ) : envError ? (
            <ErrorState message={envError} />
          ) : (
            <div className="rounded-3xl neu-panel p-5 space-y-4">
              <div>
                <div className="flex items-center gap-2 text-xs font-semibold text-[#1D4ED8]">
                  <MapPin className="w-4 h-4" />
                  Selected Location
                </div>
                <h2 className="text-lg font-bold text-[#172554] mt-1">
                  {selectedLocation?.name}
                </h2>
                <p className="text-xs text-[#64748B]">{selectedLocation?.display_name}</p>
                <p className="mt-1.5 inline-flex items-center gap-1.5 text-xs font-mono neu-inset px-3 py-1 rounded-full text-[#172554]">
                  <Navigation className="w-3 h-3 text-[#2563EB]" />
                  Lat: {selectedLocation?.latitude?.toFixed(4)} · Lon:{' '}
                  {selectedLocation?.longitude?.toFixed(4)}
                </p>
              </div>

              {airQuality?.active_classification && (
                <div className="space-y-3 pt-2">
                  <AqiBadge classification={airQuality.active_classification} />
                  <div className="grid grid-cols-2 gap-2.5 text-xs">
                    <div className="rounded-2xl neu-inset p-3">
                      <span className="text-[#475569] block">PM2.5</span>
                      <span className="font-bold text-sm">
                        {airQuality.pollutants?.pm2_5 ?? 'N/A'} µg/m³
                      </span>
                    </div>
                    <div className="rounded-2xl neu-inset p-3">
                      <span className="text-[#475569] block">PM10</span>
                      <span className="font-bold text-sm">
                        {airQuality.pollutants?.pm10 ?? 'N/A'} µg/m³
                      </span>
                    </div>
                    <div className="rounded-2xl neu-inset p-3">
                      <span className="text-[#475569] block">Ozone</span>
                      <span className="font-bold text-sm">
                        {airQuality.pollutants?.ozone ?? 'N/A'} µg/m³
                      </span>
                    </div>
                    <div className="rounded-2xl neu-inset p-3">
                      <span className="text-[#475569] block">Weather</span>
                      <span className="font-bold text-sm">
                        {weather?.temperature_c != null ? `${weather.temperature_c}°C` : 'N/A'} ·{' '}
                        {weather?.wind_speed_kmh ?? '--'} km/h
                      </span>
                    </div>
                  </div>
                  <p className="text-[11px] text-[#475569]">
                    Updated {formatTimestamp(airQuality.last_updated)}
                  </p>
                </div>
              )}

              <div className="pt-2 space-y-2.5">
                <button
                  type="button"
                  onClick={handleAskAiForLocation}
                  disabled={aiLoading}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-full neu-btn-primary px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-60"
                >
                  <Sparkles className="w-4 h-4" />
                  {aiLoading ? 'Generating Location Advice...' : 'Get AI Location Guidance'}
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/assistant')}
                  className="w-full rounded-full neu-btn-soft px-4 py-2.5 text-xs font-semibold text-[#1D4ED8]"
                >
                  Open Full AI Chat for {selectedLocation?.name}
                </button>
              </div>

              {aiNote && (
                <div className="rounded-2xl neu-inset p-3.5 text-xs space-y-2">
                  <p className="font-semibold text-[#172554]">Location Summary</p>
                  <p className="text-[#172554] leading-relaxed">{aiNote.interpretation}</p>
                  {aiNote.cards?.[0] && (
                    <p className="text-[#64748B]">
                      <strong>Top tip:</strong> {aiNote.cards[0].action}
                    </p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

