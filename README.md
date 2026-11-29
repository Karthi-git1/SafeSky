# SafeSky – AI-Powered Urban Air Quality Assistant

> **"Breathe Better. Live Smarter. Keep Your Sky Safe."**

SafeSky is a full-stack GenAI-powered urban air quality assistant built with **React + Vite + Tailwind CSS**, **FastAPI + Pydantic + HTTPX**, **Groq API**, **MongoDB Atlas (PyMongo)**, **Open-Meteo Air Quality & Weather APIs**, and **OpenStreetMap / Nominatim + React Leaflet**.

---

## Core Features

1. **Cloud-Inspired Landing Page & Onboarding**: Interactive sky-themed hero with the SafeSky cloud mascot, optional household onboarding, and guest explorer mode.
2. **Real-Time Environmental Dashboard**: Live US EPA AQI or Indian CPCB AQI (strictly separated scales), PM2.5, PM10, O₃, NO₂, CO, SO₂, current weather, 24-hour Recharts trends, and dynamic AI action cards.
3. **Interactive Air Quality Explorer**: OpenStreetMap + React Leaflet map with debounced Nominatim location search, browser geolocation, and click-anywhere coordinate inspection.
4. **SafeSky AI Assistant**: Conversational Groq LLM reasoning grounded in live location readings, forecast data, and household preferences, with structured responses and prompt-injection protection.
5. **Smart Daily Planner**: Morning, Afternoon, and Evening activity plans backed by real 24-hour Open-Meteo hourly forecasts.
6. **Indoor Air Advisor & Product Guidance**: Room-specific ventilation, filtration, cooking, humidity, and plant-limitation guidance, plus unbiased category criteria for HEPA purifiers, certified masks, and monitors.
7. **Sustainable Living Module**: Practical low-emission alternatives with a clear distinction between personal exposure reduction and total emission reduction.
8. **Environmental Impact Tracker**: Backend CO₂e commute comparison calculator (`Avoided = Baseline − Alternative`) using UK DESNZ/DEFRA and US EPA emission factors.
9. **Live Environmental Alerts & History**: Non-redundant notifications for worsening AQI, forecast spikes, sensitive household precautions, and MongoDB-backed history.

---

## Project Structure

```text
SafeSky/
├── .env.example
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
└── frontend/
    ├── package.json
    ├── public/assets/
    └── src/
        ├── components/
        ├── context/
        ├── pages/
        ├── services/
        ├── test/
        └── utils/
```

---

## Prerequisites

- **Python** 3.11+ (tested on Python 3.13)
- **Node.js** 18+ and **npm**
- **Groq API Key** from [Groq Console](https://console.groq.com/keys)
- **MongoDB Atlas URI** (optional for local development; SafeSky automatically falls back to an in-memory session store if `MONGODB_URI` is unset and clearly reports `storage_mode` in `/api/health`)

---

## Configuration

1. Copy `.env.example` to `.env` (in the root or `backend/.env`):
   ```bash
   cp .env.example backend/.env
   ```
2. Fill in your secrets in `backend/.env`:
   - `GROQ_API_KEY`: Your Groq API key (never placed in frontend files)
   - `GROQ_MODEL`: Configurable model (default: `llama-3.3-70b-versatile`)
   - `MONGODB_URI`: Your MongoDB Atlas connection string
   - `ALLOWED_ORIGINS`: Frontend URL (default: `http://localhost:5173,http://127.0.0.1:5173`)

---

## Local Development

### 1. Backend (FastAPI)

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs are available at `http://localhost:8000/docs`.

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Testing

### Backend Tests (`pytest`)
```bash
python -m pytest backend/tests -v
```

### Frontend Tests (`vitest`)
```bash
cd frontend
npm test
```

### Production Build Check
```bash
cd frontend
npm run build
```

---


## Deployment Guide

1. **Backend (Render / Railway / Fly.io / Cloud Run)**:
   - Set working directory to `backend`.
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Configure environment variables: `APP_ENV=production`, `GROQ_API_KEY`, `GROQ_MODEL`, `MONGODB_URI`, `MONGODB_DB_NAME`, and `ALLOWED_ORIGINS=<your-frontend-origin>`.
2. **Frontend (Vercel / Netlify / Cloudflare Pages)**:
   - Set root directory to `frontend`.
   - Build command: `npm run build`
   - Output directory: `dist`
   - Set `VITE_API_BASE_URL` to your deployed FastAPI backend URL.
