import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Wind,
  Sparkles,
  CalendarClock,
  Home,
  Leaf,
  BarChart3,
  ArrowRight,
  Compass,
  BrainCircuit,
  ShieldCheck,
  Cloud,
} from 'lucide-react';
import MascotBadge from '../components/common/MascotBadge';
import { useSafeSky } from '../context/SafeSkyContext';

const CAPABILITIES = [
  {
    icon: Wind,
    title: 'Real-time Air Quality Monitoring',
    desc: 'Track live US EPA & Indian CPCB AQI, PM2.5, PM10, Ozone, NO₂, CO, and local weather with transparent timestamps.',
  },
  {
    icon: Sparkles,
    title: 'AI-Powered Recommendations',
    desc: 'Ask SafeSky AI anything about today’s air, family protection, or outdoor plans—reasoned from live environmental data.',
  },
  {
    icon: CalendarClock,
    title: 'Smart Daily Planner',
    desc: 'Plan morning, afternoon, and evening routines using actual hourly pollution and wind forecasts.',
  },
  {
    icon: Home,
    title: 'Indoor Air Quality Advisor',
    desc: 'Get tailored ventilation, filtration, cooking, and humidity guidance plus unbiased buying criteria for air gear.',
  },
  {
    icon: Leaf,
    title: 'Sustainable Lifestyle Guidance',
    desc: 'Discover practical low-emission daily alternatives while understanding exposure reduction vs. emission reduction.',
  },
  {
    icon: BarChart3,
    title: 'Environmental Impact Tracking',
    desc: 'Compare commute choices with verified DEFRA & EPA emission factors to quantify daily, weekly, and monthly CO₂e savings.',
  },
];

const STEPS = [
  {
    num: '01',
    icon: Compass,
    title: 'Discover',
    desc: 'Check live air quality, pollutants, and weather in your city—or explore any coordinates on the interactive map.',
  },
  {
    num: '02',
    icon: BrainCircuit,
    title: 'Understand',
    desc: 'Let SafeSky AI interpret hourly forecasts alongside your household profile, children, elderly care, and lifestyle.',
  },
  {
    num: '03',
    icon: ShieldCheck,
    title: 'Act',
    desc: 'Follow practical routines to protect your indoor and outdoor air exposure while cutting avoidable daily emissions.',
  },
];

export default function LandingPage() {
  const navigate = useNavigate();
  const { setShowOnboarding } = useSafeSky();

  const handleGetStarted = () => {
    setShowOnboarding(true);
    navigate('/dashboard');
  };

  return (
    <div className="min-h-screen bg-[#ECF0F3] text-[#172554]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 neu-header">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <MascotBadge size="xs" alt="SafeSky logo mascot" />
            <span className="text-xl font-extrabold tracking-tight text-[#172554]">SafeSky</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-[#172554]/80">
            <a href="#features" className="hover:text-[#1D4ED8] transition">
              Capabilities
            </a>
            <a href="#how-it-works" className="hover:text-[#1D4ED8] transition">
              How It Works
            </a>
            <Link to="/explorer" className="hover:text-[#1D4ED8] transition">
              Map Explorer
            </Link>
            <Link to="/assistant" className="hover:text-[#1D4ED8] transition">
              AI Assistant
            </Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/dashboard"
              className="rounded-full neu-btn-soft px-4 py-2 text-xs sm:text-sm font-semibold text-[#1D4ED8]"
            >
              Open Dashboard
            </Link>
            <button
              type="button"
              onClick={handleGetStarted}
              className="rounded-full neu-btn-primary px-5 py-2 text-xs sm:text-sm font-semibold text-white"
            >
              Get Started
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section with supplied blue sky & clouds background */}
      <section className="relative overflow-hidden sky-hero-bg min-h-[calc(100vh-68px)] flex items-center">
        {/* Subtle animated cloud accents */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute top-10 left-8 opacity-40 text-white animate-drift"
        >
          <Cloud className="w-20 h-20 fill-white/70" />
        </div>
        <div
          aria-hidden="true"
          className="pointer-events-none absolute top-24 right-12 opacity-30 text-white animate-drift"
          style={{ animationDelay: '3s' }}
        >
          <Cloud className="w-28 h-28 fill-white/60" />
        </div>

        <div className="relative max-w-7xl mx-auto w-full px-4 sm:px-6 py-12 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-6 space-y-6">
            <span className="inline-flex items-center gap-2 rounded-full bg-[#ECF0F3] px-4 py-1.5 text-xs font-semibold text-[#1D4ED8] shadow-md">
              <Sparkles className="w-3.5 h-3.5 text-[#38BDF8]" />
              Breathe Better. Live Smarter. Keep Your Sky Safe.
            </span>

            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white drop-shadow-sm leading-tight">
              SafeSky
              <span className="block text-2xl sm:text-3xl font-bold text-[#E0F2FE] mt-2">
                Your Personal AI Air Quality Companion
              </span>
            </h1>

            <p className="text-base sm:text-lg text-white/95 max-w-xl leading-relaxed drop-shadow-xs">
              Understand the air around you. Protect your family. Make smarter choices for a
              cleaner tomorrow.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <button
                type="button"
                onClick={handleGetStarted}
                className="inline-flex items-center gap-2 rounded-full neu-btn-primary px-6 py-3.5 text-sm sm:text-base font-semibold text-white"
              >
                Get Started
                <ArrowRight className="w-4 h-4" />
              </button>
              <Link
                to="/explorer"
                className="inline-flex items-center gap-2 rounded-full bg-[#ECF0F3] px-6 py-3.5 text-sm sm:text-base font-semibold text-[#172554] hover:bg-white shadow-lg transition"
              >
                Explore Air Quality
              </Link>
            </div>
          </div>

          <div className="lg:col-span-6 flex items-center justify-center">
            <div className="rounded-[2rem] bg-white/35 backdrop-blur-xl border border-white/60 px-7 py-6 shadow-[0_20px_50px_rgba(23,37,84,0.18)] text-center max-w-sm w-full">
              <MascotBadge
                size="hero"
                animate
                alt="SafeSky light-blue cloud AI mascot"
                className="mx-auto"
              />
              <p className="mt-2 text-base font-bold text-[#172554]">Meet SafeSky AI</p>
              <p className="mt-1 text-xs font-medium text-[#172554]/85 leading-relaxed">
                Live local air intelligence & personalized guidance for your family.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 py-16">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-[#172554]">
            Everything You Need for Safer Air Decisions
          </h2>
          <p className="mt-2 text-sm sm:text-base text-[#475569]">
            Beyond raw AQI numbers—contextual intelligence tailored to your location, home, and
            daily routine.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-7">
          {CAPABILITIES.map((cap) => {
            const Icon = cap.icon;
            return (
              <div
                key={cap.title}
                className="rounded-3xl neu-card p-6"
              >
                <div className="w-12 h-12 rounded-2xl neu-inset text-[#1D4ED8] flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" aria-hidden="true" />
                </div>
                <h3 className="text-base font-bold text-[#172554]">{cap.title}</h3>
                <p className="mt-2 text-sm text-[#475569] leading-relaxed">{cap.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="rounded-3xl neu-panel p-8 sm:p-10">
            <div className="text-center max-w-2xl mx-auto mb-10">
              <h2 className="text-2xl sm:text-3xl font-bold text-[#172554]">How SafeSky Works</h2>
              <p className="mt-2 text-sm sm:text-base text-[#475569]">
                Three simple steps from live measurements to safer, lower-emission choices.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {STEPS.map((step) => {
                const Icon = step.icon;
                return (
                  <div
                    key={step.num}
                    className="rounded-2xl neu-inset p-6 flex flex-col gap-3"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold tracking-wider uppercase text-[#1D4ED8]">
                        Step {step.num}
                      </span>
                      <Icon className="w-5 h-5 text-[#0284C7]" aria-hidden="true" />
                    </div>
                    <h3 className="text-lg font-bold text-[#172554]">{step.title}</h3>
                    <p className="text-sm text-[#475569] leading-relaxed">{step.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <div className="rounded-2xl neu-card px-5 py-4 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#475569]">
          <div className="flex items-center gap-2">
            <MascotBadge size="xs" />
            <span className="font-semibold text-[#172554]">SafeSky</span>
            <span>— Breathe Better. Live Smarter. Keep Your Sky Safe.</span>
          </div>
          <p>Live local environmental data · Personalized SafeSky AI guidance</p>
        </div>
      </footer>
    </div>
  );
}

