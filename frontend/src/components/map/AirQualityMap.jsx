import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import AqiBadge from '../common/AqiBadge';

// Fix default Leaflet marker icon assets under Vite bundling
const markerIcon = new L.Icon({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

function MapViewportUpdater({ center }) {
  const map = useMap();
  useEffect(() => {
    if (center?.[0] != null && center?.[1] != null) {
      map.flyTo(center, 11, { duration: 0.8 });
    }
  }, [center, map]);
  return null;
}

function MapClickHandler({ onSelectCoords }) {
  useMapEvents({
    click(e) {
      onSelectCoords(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

export default function AirQualityMap({
  location,
  airQuality,
  weather,
  onSelectCoords,
  exploredPoints = [],
}) {
  const lat = location?.latitude ?? 12.9716;
  const lon = location?.longitude ?? 77.5946;

  return (
    <div className="rounded-3xl overflow-hidden neu-panel p-2">
      <MapContainer
        center={[lat, lon]}
        zoom={11}
        scrollWheelZoom={true}
        className="h-[420px] sm:h-[480px] w-full"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapViewportUpdater center={[lat, lon]} />
        <MapClickHandler onSelectCoords={onSelectCoords} />

        {/* Active selected location marker with live API data */}
        <Marker position={[lat, lon]} icon={markerIcon}>
          <Popup>
            <div className="min-w-[210px] space-y-2 p-1">
              <div>
                <p className="font-bold text-sm text-[#172554]">{location?.name}</p>
                <p className="text-[11px] text-[#64748B]">
                  {lat.toFixed(4)}, {lon.toFixed(4)}
                </p>
              </div>
              {airQuality?.active_classification ? (
                <>
                  <AqiBadge classification={airQuality.active_classification} compact />
                  <div className="grid grid-cols-2 gap-1 text-[11px] text-[#172554] pt-1">
                    <span>PM2.5: {airQuality.pollutants?.pm2_5 ?? 'N/A'} µg/m³</span>
                    <span>PM10: {airQuality.pollutants?.pm10 ?? 'N/A'} µg/m³</span>
                    <span>O₃: {airQuality.pollutants?.ozone ?? 'N/A'} µg/m³</span>
                    <span>
                      Temp: {weather?.temperature_c != null ? `${weather.temperature_c}°C` : 'N/A'}
                    </span>
                  </div>
                </>
              ) : (
                <p className="text-xs text-[#64748B]">Fetching live AQI...</p>
              )}
            </div>
          </Popup>
        </Marker>

        {/* Previously explored real-API locations in this session */}
        {exploredPoints
          .filter(
            (pt) =>
              Math.abs(pt.latitude - lat) > 0.01 || Math.abs(pt.longitude - lon) > 0.01
          )
          .map((pt) => (
            <Marker
              key={`${pt.latitude}-${pt.longitude}`}
              position={[pt.latitude, pt.longitude]}
              icon={markerIcon}
              eventHandlers={{
                click: () => onSelectCoords(pt.latitude, pt.longitude, pt),
              }}
            >
              <Popup>
                <div className="space-y-1 text-xs">
                  <p className="font-bold text-[#172554]">{pt.name}</p>
                  {pt.active_classification && (
                    <AqiBadge classification={pt.active_classification} compact />
                  )}
                  <p className="text-[#64748B]">Click marker to inspect</p>
                </div>
              </Popup>
            </Marker>
          ))}
      </MapContainer>
    </div>
  );
}

