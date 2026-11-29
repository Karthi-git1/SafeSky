import React, { useEffect, useState } from 'react';
import { NavLink, Link } from 'react-router-dom';
import {
  LayoutDashboard,
  MapPin,
  MessageCircle,
  CalendarClock,
  Home,
  Leaf,
  BarChart3,
  UserCog,
  Bell,
  Menu,
  X,
  LocateFixed,
  Sparkles,
  AlertTriangle,
  Info,
  AlertOctagon,
} from 'lucide-react';
import { useSafeSky } from '../../context/SafeSkyContext';
import MascotBadge from '../common/MascotBadge';
import { formatTimestamp } from '../../utils/aqi';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/explorer', label: 'Air Quality Explorer', icon: MapPin },
  { to: '/assistant', label: 'SafeSky AI Assistant', icon: MessageCircle },
  { to: '/planner', label: 'Smart Daily Planner', icon: CalendarClock },
  { to: '/indoor', label: 'Indoor Air Advisor', icon: Home },
  { to: '/sustainable', label: 'Sustainable Living', icon: Leaf },
  { to: '/impact', label: 'Impact Tracker', icon: BarChart3 },
  { to: '/profile', label: 'Profile & Settings', icon: UserCog },
];

export default function AppShell({ children }) {
  const {
    selectedLocation,
    aqiStandard,
    setAqiStandard,
    alerts,
    detectCurrentLocation,
    profile,
    setShowOnboarding,
    airQuality,
    loadHealthAndProfile,
    refreshEnvironmentalData,
  } = useSafeSky();

  useEffect(() => {
    loadHealthAndProfile();
  }, [loadHealthAndProfile]);

  useEffect(() => {
    refreshEnvironmentalData();
  }, [refreshEnvironmentalData]);

  const [mobileOpen, setMobileOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [geoLoading, setGeoLoading] = useState(false);
  const [geoError, setGeoError] = useState(null);

  useEffect(() => {
    if (!mobileOpen && !alertsOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        setMobileOpen(false);
        setAlertsOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileOpen, alertsOpen]);

  const handleGeolocate = async () => {
    setGeoLoading(true);
    setGeoError(null);
    try {
      await detectCurrentLocation();
    } catch (err) {
      setGeoError(err.message);
    } finally {
      setGeoLoading(false);
    }
  };

  const navLinkClass = ({ isActive }) =>
    `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
      isActive
        ? 'neu-btn-primary text-white'
        : 'text-[#172554] hover:shadow-[4px_4px_10px_#C3DAEE,-4px_-4px_10px_#FFFFFF] hover:bg-[#EEF7FF] hover:text-[#1D4ED8]'
    }`;

  return (
    <div className="min-h-screen bg-[#ECF0F3] text-[#172554] flex">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 rounded-full neu-btn-primary px-4 py-2 text-xs font-semibold text-white"
      >
        Skip to main content
      </a>
      {/* Desktop Sidebar */}
      <aside
        aria-label="Primary navigation"
        className="hidden lg:flex lg:flex-col lg:w-68 lg:shrink-0 bg-[#ECF0F3] shadow-[8px_0_20px_#D1D9E6]"
      >
        <div className="p-5 flex items-center gap-3">
          <Link to="/" className="flex items-center gap-2.5 group">
            <MascotBadge size="sm" alt="SafeSky mascot logo" />
            <div>
              <span className="block text-lg font-bold tracking-tight text-[#172554] group-hover:text-[#1D4ED8]">
                SafeSky
              </span>
              <span className="block text-[11px] font-medium text-[#475569]">
                Urban Air Assistant
              </span>
            </div>
          </Link>
        </div>

        <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink key={item.to} to={item.to} className={navLinkClass}>
                <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 space-y-3">
          <div className="rounded-2xl neu-card p-3.5">
            <p className="text-xs font-semibold text-[#172554] flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#1D4ED8]" aria-hidden="true" />
              {profile?.display_name ? `Hi, ${profile.display_name}` : 'Guest Explorer Mode'}
            </p>
            <p className="text-[11px] text-[#475569] mt-1">
              Personalize recommendations with your household profile.
            </p>
            <button
              type="button"
              onClick={() => setShowOnboarding(true)}
              className="mt-2.5 w-full rounded-full neu-btn-soft px-3 py-1.5 text-xs font-semibold text-[#1D4ED8]"
            >
              {profile ? 'Update Onboarding' : 'Personalize Profile'}
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-[#172554]/30 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside
            aria-label="Mobile navigation"
            className="relative z-10 w-72 max-w-[85vw] bg-[#E8F3FC] border-r border-white/80 h-full shadow-2xl flex flex-col"
          >
            <div className="p-4 border-b border-sky-100 flex items-center justify-between">
              <Link
                to="/"
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2"
              >
                <MascotBadge size="xs" />
                <span className="font-bold text-lg text-[#172554]">SafeSky</span>
              </Link>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="p-2 rounded-lg hover:bg-sky-50"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 p-4 space-y-1.5 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={navLinkClass}
                    onClick={() => setMobileOpen(false)}
                  >
                    <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Utility Header */}
        <header className="sticky top-0 z-30 neu-header px-4 sm:px-6 py-3">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="lg:hidden p-2 rounded-xl neu-btn-soft text-[#172554]"
              >
                <Menu className="w-5 h-5" />
              </button>

              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-[#1D4ED8] shrink-0" aria-hidden="true" />
                <div>
                  <span className="text-sm font-semibold text-[#172554]">
                    {selectedLocation?.name || 'Select Location'}
                  </span>
                  {airQuality?.last_updated && (
                    <span className="hidden sm:inline text-xs text-[#475569] ml-2">
                      Updated {formatTimestamp(airQuality.last_updated)}
                    </span>
                  )}
                </div>
              </div>

              <button
                type="button"
                onClick={handleGeolocate}
                disabled={geoLoading}
                title="Use my current location"
                className="inline-flex items-center gap-1.5 rounded-xl neu-btn-soft px-3 py-1.5 text-xs font-semibold text-[#1D4ED8] disabled:opacity-60"
              >
                <LocateFixed className="w-3.5 h-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">
                  {geoLoading ? 'Locating...' : 'My Location'}
                </span>
              </button>
            </div>

            <div className="flex items-center gap-3">
              {/* Strict AQI Standard Selector */}
              <div
                role="group"
                aria-label="Select AQI Scale Standard"
                title="US AQI and Indian CPCB measure the same pollutants using different regional threshold scales."
                className="inline-flex rounded-xl neu-inset p-1 text-xs"
              >
                <button
                  type="button"
                  onClick={() => setAqiStandard('US_AQI')}
                  aria-pressed={aqiStandard === 'US_AQI'}
                  className={`px-3 py-1 rounded-lg font-semibold transition ${
                    aqiStandard === 'US_AQI'
                      ? 'neu-btn-primary text-white'
                      : 'text-[#475569] hover:text-[#172554]'
                  }`}
                >
                  US AQI
                </button>
                <button
                  type="button"
                  onClick={() => setAqiStandard('CPCB_AQI')}
                  aria-pressed={aqiStandard === 'CPCB_AQI'}
                  className={`px-3 py-1 rounded-lg font-semibold transition ${
                    aqiStandard === 'CPCB_AQI'
                      ? 'neu-btn-primary text-white'
                      : 'text-[#475569] hover:text-[#172554]'
                  }`}
                >
                  Indian CPCB
                </button>
              </div>

              {/* Alerts Bell */}
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setAlertsOpen((v) => !v)}
                  aria-label={`Notifications (${alerts.length})`}
                  aria-expanded={alertsOpen}
                  className="relative p-2.5 rounded-xl neu-btn-soft text-[#172554]"
                >
                  <Bell className="w-4 h-4" />
                  {alerts.length > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#DC2626] text-white text-[10px] font-bold flex items-center justify-center">
                      {alerts.length}
                    </span>
                  )}
                </button>

                {alertsOpen && (
                  <div
                    role="region"
                    aria-label="Environmental alerts"
                    className="absolute right-0 mt-3 w-80 sm:w-96 rounded-2xl neu-panel p-4 z-50"
                  >
                    <div className="flex items-center justify-between pb-2 border-b border-sky-100">
                      <h3 className="text-sm font-semibold text-[#172554]">
                        SafeSky Live Alerts
                      </h3>
                      <button
                        type="button"
                        onClick={() => setAlertsOpen(false)}
                        className="text-xs text-[#64748B] hover:text-[#172554]"
                      >
                        Close
                      </button>
                    </div>
                    <div className="mt-3 space-y-2.5 max-h-80 overflow-y-auto">
                      {alerts.length === 0 ? (
                        <p className="text-xs text-[#64748B] py-4 text-center">
                          No active pollution alerts for {selectedLocation?.name}.
                        </p>
                      ) : (
                        alerts.map((alert) => (
                          <div
                            key={alert.id}
                            className={`rounded-xl border p-3 text-xs ${
                              alert.severity === 'danger'
                                ? 'bg-red-50 border-red-200 text-red-900'
                                : alert.severity === 'warning'
                                ? 'bg-amber-50 border-amber-200 text-amber-900'
                                : 'bg-sky-50 border-sky-200 text-sky-900'
                            }`}
                          >
                            <div className="flex items-start gap-2">
                              {alert.severity === 'danger' ? (
                                <AlertOctagon className="w-4 h-4 shrink-0 mt-0.5" />
                              ) : alert.severity === 'warning' ? (
                                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                              ) : (
                                <Info className="w-4 h-4 shrink-0 mt-0.5" />
                              )}
                              <div>
                                <p className="font-semibold">{alert.title}</p>
                                <p className="mt-0.5 leading-relaxed">{alert.message}</p>
                                <p className="mt-1 text-[10px] opacity-80">
                                  {alert.source} · {formatTimestamp(alert.timestamp)}
                                </p>
                              </div>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {geoError && (
            <p role="alert" className="max-w-7xl mx-auto mt-2 text-xs text-red-600">
              Location access note: {geoError}
            </p>
          )}
        </header>

        <main id="main-content" className="flex-1 px-4 sm:px-6 py-6 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}

