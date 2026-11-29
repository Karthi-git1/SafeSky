import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import LandingPage from '../pages/LandingPage';
import DashboardPage from '../pages/DashboardPage';
import ProfilePage from '../pages/ProfilePage';
import ImpactTrackerPage from '../pages/ImpactTrackerPage';
import AssistantPage from '../pages/AssistantPage';
import AppShell from '../components/layout/AppShell';
import OnboardingModal from '../components/layout/OnboardingModal';
import AqiBadge from '../components/common/AqiBadge';
import AqiGaugeRing from '../components/common/AqiGaugeRing';
import PollutantPillMeters from '../components/common/PollutantPillMeters';
import { SafeSkyProvider } from '../context/SafeSkyContext';
import { safeSkyApi } from '../services/api';

const ROUTER_FUTURE = { v7_startTransition: true, v7_relativeSplatPath: true };

vi.mock('../services/api', () => ({
  extractApiError: (e, fb) => e?.message || fb,
  safeSkyApi: {
    getHealth: vi.fn().mockResolvedValue({ status: 'ok', ai_configured: false, database_connected: false }),
    getProfile: vi.fn().mockResolvedValue({ found: false, profile: null }),
    getAirQuality: vi.fn().mockResolvedValue({
      latitude: 12.9716,
      longitude: 77.5946,
      last_updated: '2026-11-28T15:00',
      data_source: 'Open-Meteo Air Quality API',
      active_classification: {
        standard: 'US_AQI',
        standard_label: 'US EPA AQI',
        value: 58,
        category: 'Moderate',
        severity_level: 2,
        health_guidance: 'Air quality is acceptable.',
      },
      pollutants: { pm2_5: 15.2, pm10: 28.4, ozone: 44.0, nitrogen_dioxide: 21.0, carbon_monoxide: 420.0 },
    }),
    getWeather: vi.fn().mockResolvedValue({
      temperature_c: 25.0,
      humidity_percent: 55,
      wind_speed_kmh: 11.2,
      wind_direction_cardinal: 'E',
      weather_condition: 'Partly cloudy',
    }),
    getForecast: vi.fn().mockResolvedValue({ hourly: [] }),
    getAlerts: vi.fn().mockResolvedValue([]),
    getOverview: vi.fn().mockResolvedValue({
      air_quality: {
        latitude: 12.9716,
        longitude: 77.5946,
        last_updated: '2026-11-28T15:00',
        data_source: 'Live Air Quality Feed',
        active_classification: {
          standard: 'US_AQI',
          standard_label: 'US EPA AQI',
          value: 58,
          category: 'Moderate',
          severity_level: 2,
          health_guidance: 'Air quality is acceptable.',
          dominant_pollutant: 'PM2.5',
        },
        pollutants: { pm2_5: 15.2, pm10: 28.4, ozone: 44.0, nitrogen_dioxide: 21.0, carbon_monoxide: 420.0, sulphur_dioxide: 3.1 },
      },
      weather: {
        temperature_c: 25.0,
        apparent_temperature_c: 26.1,
        humidity_percent: 55,
        wind_speed_kmh: 11.2,
        wind_direction_deg: 90,
        wind_direction_cardinal: 'E',
        weather_condition: 'Partly cloudy',
        last_updated: '2026-11-28T15:00',
      },
      forecast: { hourly: [] },
      alerts: [],
    }),
    getRecommendations: vi.fn().mockResolvedValue({
      ai_available: true,
      interpretation: 'Air is acceptable today for normal outdoor plans.',
      cards: [],
    }),
    getHistory: vi.fn().mockResolvedValue({ pollution_history: [], user_activities: [], saved_plans: [] }),
    saveProfile: vi.fn().mockImplementation(async (payload) => ({
      saved: true,
      profile: { ...payload },
    })),
    getChatHistory: vi.fn().mockResolvedValue({ messages: [] }),
    chatWithAssistant: vi.fn().mockResolvedValue({
      conversation_id: 'conv_1',
      ai_available: true,
      model_used: 'llama-3.3-70b-versatile',
      timestamp: '2026-11-28T15:05:00Z',
      structured: {
        reply: 'Outdoor walking is acceptable today with US AQI at 58 (Moderate).',
        recommended_actions: ['Prefer shaded parks away from busy roads.'],
        precautions: ['Environmental guidance only.'],
        data_sources_and_timestamps: ['Open-Meteo Air Quality API'],
      },
    }),
    calculateImpact: vi.fn().mockResolvedValue({
      inputs: { trips_per_week: 5, distance_km: 18, alternative_mode: 'metro_rail' },
      baseline_emissions_kg: { daily: 2.664, weekly: 13.32, monthly: 57.68 },
      alternative_emissions_kg: { daily: 0.522, weekly: 2.61, monthly: 11.3 },
      avoided_emissions_kg: { daily: 2.142, weekly: 10.71, monthly: 46.37 },
      reduction_percentage: 80.4,
      assumptions: ['Sample verified assumption'],
      sources: ['UK DESNZ / DEFRA'],
      saved_to_history: true,
    }),
  },
}));

describe('SafeSky Frontend Components & Workflows', () => {
  beforeEach(() => {
    localStorage.clear();
    Element.prototype.scrollIntoView = vi.fn();
  });

  it('renders Landing Page hero, mascot, and primary CTAs', () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <LandingPage />
        </MemoryRouter>
      </SafeSkyProvider>
    );
    expect(screen.getByText('Your Personal AI Air Quality Companion')).toBeInTheDocument();
    expect(screen.getByAltText('SafeSky light-blue cloud AI mascot')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Get Started/i }).length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: /Explore Air Quality/i })).toBeInTheDocument();
  });

  it('displays AqiBadge with scale label and category text (accessible beyond color)', () => {
    render(
      <AqiBadge
        classification={{
          standard: 'CPCB_AQI',
          standard_label: 'Indian CPCB AQI',
          value: 145,
          category: 'Moderately Polluted',
          severity_level: 3,
        }}
      />
    );
    expect(screen.getByText('Moderately Polluted')).toBeInTheDocument();
    expect(screen.getByText('(145)')).toBeInTheDocument();
    expect(screen.getByText(/Indian CPCB AQI/)).toBeInTheDocument();
  });

  it('submits Environmental Impact Tracker and displays calculated savings', async () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <ImpactTrackerPage />
        </MemoryRouter>
      </SafeSkyProvider>
    );
    fireEvent.click(screen.getByRole('button', { name: /Calculate Avoided Emissions/i }));
    await waitFor(() => {
      expect(safeSkyApi.calculateImpact).toHaveBeenCalled();
      expect(screen.getByText('2.142')).toBeInTheDocument();
      expect(screen.getByText(/80\.4% lower than baseline/)).toBeInTheDocument();
    });
  });

  it('sends a question in SafeSky AI Assistant and renders structured response', async () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <AssistantPage />
        </MemoryRouter>
      </SafeSkyProvider>
    );
    const input = await screen.findByLabelText(/Ask SafeSky AI a question/i);
    fireEvent.change(input, { target: { value: 'Is it safe to go outside today?' } });
    fireEvent.submit(input.closest('form'));

    await waitFor(() => {
      expect(safeSkyApi.chatWithAssistant).toHaveBeenCalled();
      expect(
        screen.getByText(/Outdoor walking is acceptable today with US AQI at 58/i)
      ).toBeInTheDocument();
    });
  });

  it('renders Neumorphic AqiGaugeRing and vertical PollutantPillMeters cleanly', () => {
    const pollutants = {
      pm2_5: 12.4,
      pm10: 24.0,
      ozone: 66.0,
      nitrogen_dioxide: 18.5,
      carbon_monoxide: 410.0,
    };
    render(
      <div>
        <AqiGaugeRing
          classification={{
            standard: 'CPCB_AQI',
            standard_label: 'Indian CPCB AQI',
            value: 66,
            category: 'Satisfactory',
            severity_level: 2,
            dominant_pollutant: 'O3',
          }}
          pollutants={pollutants}
        />
        <PollutantPillMeters pollutants={pollutants} />
      </div>
    );
    expect(screen.getByText('66')).toBeInTheDocument();
    expect(screen.getByText('Satisfactory')).toBeInTheDocument();
    expect(screen.getByText('O3')).toBeInTheDocument();
    expect(screen.getByText('PM2.5')).toBeInTheDocument();
    expect(screen.getByText('12.4')).toBeInTheDocument();
    expect(screen.getByText('WHO ≤15')).toBeInTheDocument();
  });

  it('renders DashboardPage air quality ring, weather, and accessible pollutant bars', async () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <AppShell>
            <DashboardPage />
          </AppShell>
        </MemoryRouter>
      </SafeSkyProvider>
    );
    await waitFor(() => {
      expect(screen.getByText('58')).toBeInTheDocument();
      expect(screen.getByText('25°C')).toBeInTheDocument();
      expect(screen.getByText('Partly cloudy')).toBeInTheDocument();
      expect(screen.getAllByRole('progressbar').length).toBeGreaterThanOrEqual(6);
    });
  });

  it('saves household preferences in ProfilePage', async () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <ProfilePage />
        </MemoryRouter>
      </SafeSkyProvider>
    );
    await waitFor(() => {
      expect(safeSkyApi.getHistory).toHaveBeenCalled();
    });
    const nameInput = screen.getByLabelText(/Display Name/i);
    fireEvent.change(nameInput, { target: { value: 'Karthika' } });
    fireEvent.click(screen.getByRole('button', { name: /Save Settings/i }));
    await waitFor(() => {
      expect(safeSkyApi.saveProfile).toHaveBeenCalled();
      expect(screen.getByText(/Profile preferences saved/i)).toBeInTheDocument();
    });
  });

  it('supports accessible OnboardingModal dialog and Escape dismissal', async () => {
    render(
      <SafeSkyProvider>
        <MemoryRouter future={ROUTER_FUTURE}>
          <LandingPage />
          <OnboardingModal />
        </MemoryRouter>
      </SafeSkyProvider>
    );
    fireEvent.click(screen.getAllByRole('button', { name: /Get Started/i })[0]);
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    fireEvent.keyDown(window, { key: 'Escape' });
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });
  });
});

