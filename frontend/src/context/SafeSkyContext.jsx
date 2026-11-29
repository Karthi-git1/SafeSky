import React, { createContext, useCallback, useContext, useRef, useState } from 'react';
import { extractApiError, safeSkyApi } from '../services/api';

const SafeSkyContext = createContext(null);

const SESSION_STORAGE_KEY = 'safesky_session_id';
const LOCATION_STORAGE_KEY = 'safesky_selected_location';
const STANDARD_STORAGE_KEY = 'safesky_aqi_standard';
const ONBOARDED_STORAGE_KEY = 'safesky_onboarded';

// Default starting coordinates (Bengaluru) used only to query real live Open-Meteo data
// until the user selects another city or shares browser geolocation.
const DEFAULT_LOCATION = {
  name: 'Bengaluru',
  display_name: 'Bengaluru, Karnataka, India',
  latitude: 12.9716,
  longitude: 77.5946,
};

function getOrCreateSessionId() {
  let id = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!id) {
    id = `sess_${crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36)}`;
    localStorage.setItem(SESSION_STORAGE_KEY, id);
  }
  return id;
}

export function SafeSkyProvider({ children }) {
  const [sessionId] = useState(getOrCreateSessionId);
  const [selectedLocation, setSelectedLocationState] = useState(() => {
    try {
      const raw = localStorage.getItem(LOCATION_STORAGE_KEY);
      return raw ? JSON.parse(raw) : DEFAULT_LOCATION;
    } catch {
      return DEFAULT_LOCATION;
    }
  });
  const [aqiStandard, setAqiStandardState] = useState(
    () => localStorage.getItem(STANDARD_STORAGE_KEY) || 'US_AQI'
  );
  const [profile, setProfile] = useState(null);
  const [showOnboarding, setShowOnboarding] = useState(false);

  const [airQuality, setAirQuality] = useState(null);
  const [weather, setWeather] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [recommendations, setRecommendations] = useState(null);

  const [envLoading, setEnvLoading] = useState(false);
  const [envError, setEnvError] = useState(null);
  const [recsLoading, setRecsLoading] = useState(false);
  const [healthStatus, setHealthStatus] = useState(null);
  const inFlightEnvRef = useRef({ key: null, promise: null });

  const setSelectedLocation = useCallback((loc) => {
    setSelectedLocationState((prev) => {
      const same =
        prev?.latitude === loc?.latitude &&
        prev?.longitude === loc?.longitude &&
        prev?.name === loc?.name;
      if (!same) {
        setRecommendations(null);
      }
      return loc;
    });
    localStorage.setItem(LOCATION_STORAGE_KEY, JSON.stringify(loc));
  }, []);

  const setAqiStandard = useCallback((std) => {
    setAqiStandardState((prev) => {
      if (prev !== std) {
        setRecommendations(null);
      }
      return std;
    });
    localStorage.setItem(STANDARD_STORAGE_KEY, std);
  }, []);

  const loadHealthAndProfile = useCallback(async () => {
    try {
      const [healthRes, profRes] = await Promise.all([
        safeSkyApi.getHealth(),
        safeSkyApi.getProfile(sessionId),
      ]);
      setHealthStatus(healthRes);
      if (profRes?.found && profRes.profile) {
        setProfile(profRes.profile);
        if (profRes.profile.aqi_standard && !localStorage.getItem(STANDARD_STORAGE_KEY)) {
          setAqiStandard(profRes.profile.aqi_standard);
        }
      }
    } catch {
      // Non-blocking on initial boot
    }
  }, [sessionId, setAqiStandard]);

  const refreshEnvironmentalData = useCallback(
    async (locOverride = null, stdOverride = null) => {
      const loc = locOverride || selectedLocation;
      const std = stdOverride || aqiStandard;
      if (!loc?.latitude || !loc?.longitude) return;

      const reqKey = `${Number(loc.latitude).toFixed(4)}:${Number(loc.longitude).toFixed(4)}:${std}:${sessionId}`;
      if (inFlightEnvRef.current.key === reqKey && inFlightEnvRef.current.promise) {
        return inFlightEnvRef.current.promise;
      }

      setEnvLoading(true);
      setEnvError(null);

      const run = (async () => {
        try {
          if (typeof safeSkyApi.getOverview === 'function') {
            const overview = await safeSkyApi.getOverview({
              latitude: loc.latitude,
              longitude: loc.longitude,
              standard: std,
              session_id: sessionId,
              location_name: loc.name,
            });
            if (overview.air_quality) setAirQuality(overview.air_quality);
            if (overview.weather) setWeather(overview.weather);
            if (overview.forecast) setForecast(overview.forecast);
            setAlerts(overview.alerts || []);
          } else {
            const [aqResult, wxResult, fcResult] = await Promise.allSettled([
              safeSkyApi.getAirQuality({
                latitude: loc.latitude,
                longitude: loc.longitude,
                standard: std,
                session_id: sessionId,
                location_name: loc.name,
              }),
              safeSkyApi.getWeather({
                latitude: loc.latitude,
                longitude: loc.longitude,
              }),
              safeSkyApi.getForecast({
                latitude: loc.latitude,
                longitude: loc.longitude,
                standard: std,
                hours: 24,
              }),
            ]);

            if (aqResult.status === 'fulfilled') setAirQuality(aqResult.value);
            if (wxResult.status === 'fulfilled') setWeather(wxResult.value);
            if (fcResult.status === 'fulfilled') setForecast(fcResult.value);
            if (aqResult.status === 'rejected' && wxResult.status === 'rejected') {
              throw aqResult.reason || wxResult.reason;
            }
          }
        } catch (err) {
          setEnvError(extractApiError(err, 'Unable to load live air quality and weather data.'));
        } finally {
          if (inFlightEnvRef.current.key === reqKey) {
            inFlightEnvRef.current = { key: null, promise: null };
          }
          setEnvLoading(false);
        }
      })();

      inFlightEnvRef.current = { key: reqKey, promise: run };
      return run;
    },
    [selectedLocation, aqiStandard, sessionId]
  );

  const refreshRecommendations = useCallback(
    async (locOverride = null, stdOverride = null, forceRefresh = false) => {
      const loc = locOverride || selectedLocation;
      const std = stdOverride || aqiStandard;
      if (!loc?.latitude || !loc?.longitude) return;

      setRecsLoading(true);
      try {
        const res = await safeSkyApi.getRecommendations({
          session_id: sessionId,
          latitude: loc.latitude,
          longitude: loc.longitude,
          location_name: loc.name,
          aqi_standard: std,
          force_refresh: forceRefresh,
        });
        setRecommendations(res);
      } catch {
        setRecommendations(null);
      } finally {
        setRecsLoading(false);
      }
    },
    [selectedLocation, aqiStandard, sessionId]
  );

  const selectLocationAndRefresh = useCallback(
    async (newLoc) => {
      setSelectedLocation(newLoc);
      await refreshEnvironmentalData(newLoc, aqiStandard);
    },
    [setSelectedLocation, refreshEnvironmentalData, aqiStandard]
  );

  const detectCurrentLocation = useCallback(() => {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('Geolocation is not supported by your browser.'));
        return;
      }
      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          const { latitude, longitude } = pos.coords;
          try {
            const rev = await safeSkyApi.reverseGeocode(latitude, longitude);
            await selectLocationAndRefresh(rev);
            resolve(rev);
          } catch {
            const fallback = {
              name: `${latitude.toFixed(3)}, ${longitude.toFixed(3)}`,
              display_name: `Current Location (${latitude.toFixed(4)}, ${longitude.toFixed(4)})`,
              latitude,
              longitude,
            };
            await selectLocationAndRefresh(fallback);
            resolve(fallback);
          }
        },
        (err) => {
          reject(new Error(err.message || 'Location permission was denied.'));
        },
        { enableHighAccuracy: false, timeout: 10000 }
      );
    });
  }, [selectLocationAndRefresh]);

  const saveUserProfile = useCallback(
    async (profileFields) => {
      const payload = {
        session_id: sessionId,
        ...profileFields,
      };
      const res = await safeSkyApi.saveProfile(payload);
      setProfile(res.profile);
      localStorage.setItem(ONBOARDED_STORAGE_KEY, '1');
      if (res.profile?.aqi_standard) {
        setAqiStandard(res.profile.aqi_standard);
      }
      if (res.profile?.latitude && res.profile?.longitude) {
        await selectLocationAndRefresh({
          name: res.profile.city || 'Saved City',
          display_name: res.profile.city || 'Saved City',
          latitude: res.profile.latitude,
          longitude: res.profile.longitude,
        });
      }
      return res;
    },
    [sessionId, setAqiStandard, selectLocationAndRefresh]
  );

  const completeGuestOnboarding = useCallback(() => {
    localStorage.setItem(ONBOARDED_STORAGE_KEY, '1');
    setShowOnboarding(false);
  }, []);

  return (
    <SafeSkyContext.Provider
      value={{
        sessionId,
        selectedLocation,
        setSelectedLocation: selectLocationAndRefresh,
        aqiStandard,
        setAqiStandard,
        profile,
        saveUserProfile,
        showOnboarding,
        setShowOnboarding,
        completeGuestOnboarding,
        hasOnboarded: Boolean(localStorage.getItem(ONBOARDED_STORAGE_KEY)),
        airQuality,
        weather,
        forecast,
        alerts,
        recommendations,
        recsLoading,
        refreshRecommendations,
        envLoading,
        envError,
        refreshEnvironmentalData,
        loadHealthAndProfile,
        detectCurrentLocation,
        healthStatus,
      }}
    >
      {children}
    </SafeSkyContext.Provider>
  );
}

export function useSafeSky() {
  const ctx = useContext(SafeSkyContext);
  if (!ctx) {
    throw new Error('useSafeSky must be used within a SafeSkyProvider');
  }
  return ctx;
}

