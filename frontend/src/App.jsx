import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { SafeSkyProvider } from './context/SafeSkyContext';
import AppShell from './components/layout/AppShell';
import OnboardingModal from './components/layout/OnboardingModal';
import LoadingCloud from './components/common/LoadingCloud';
import LandingPage from './pages/LandingPage';
import DashboardPage from './pages/DashboardPage';

const ExplorerPage = lazy(() => import('./pages/ExplorerPage'));
const AssistantPage = lazy(() => import('./pages/AssistantPage'));
const PlannerPage = lazy(() => import('./pages/PlannerPage'));
const IndoorAdvisorPage = lazy(() => import('./pages/IndoorAdvisorPage'));
const SustainablePage = lazy(() => import('./pages/SustainablePage'));
const ImpactTrackerPage = lazy(() => import('./pages/ImpactTrackerPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));

function AppPage({ children }) {
  return (
    <AppShell>
      <Suspense fallback={<LoadingCloud message="Loading SafeSky module..." />}>
        {children}
      </Suspense>
    </AppShell>
  );
}

export default function App() {
  return (
    <SafeSkyProvider>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <OnboardingModal />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route
            path="/dashboard"
            element={
              <AppPage>
                <DashboardPage />
              </AppPage>
            }
          />
          <Route
            path="/explorer"
            element={
              <AppPage>
                <ExplorerPage />
              </AppPage>
            }
          />
          <Route
            path="/assistant"
            element={
              <AppPage>
                <AssistantPage />
              </AppPage>
            }
          />
          <Route
            path="/planner"
            element={
              <AppPage>
                <PlannerPage />
              </AppPage>
            }
          />
          <Route
            path="/indoor"
            element={
              <AppPage>
                <IndoorAdvisorPage />
              </AppPage>
            }
          />
          <Route
            path="/sustainable"
            element={
              <AppPage>
                <SustainablePage />
              </AppPage>
            }
          />
          <Route
            path="/impact"
            element={
              <AppPage>
                <ImpactTrackerPage />
              </AppPage>
            }
          />
          <Route
            path="/profile"
            element={
              <AppPage>
                <ProfilePage />
              </AppPage>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </SafeSkyProvider>
  );
}

