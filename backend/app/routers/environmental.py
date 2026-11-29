"""Air quality, weather, forecast, and geocoding endpoints."""

import asyncio
from typing import List, Literal, Optional
from fastapi import APIRouter, HTTPException, Query

from app.database import db_manager
from app.schemas.air_quality import (
    AirQualityForecastResponse,
    AirQualityResponse,
    LocationResult,
    WeatherResponse,
)
from app.services.alerts_service import evaluate_alerts
from app.services.context_builder import record_air_quality_observation
from app.services.environmental_api import (
    ExternalAPIError,
    fetch_air_quality,
    fetch_air_quality_forecast,
    fetch_weather,
    reverse_geocode,
    search_locations,
)

router = APIRouter(prefix="/api", tags=["Environmental Data"])


@router.get("/environment/overview")
async def get_environment_overview(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI"),
    session_id: Optional[str] = Query(default=None, pattern=r"^[A-Za-z0-9_-]{3,120}$"),
    location_name: Optional[str] = Query(default=None, max_length=200),
):
    """Fetch air quality, weather, 24h forecast, and alerts in one parallel call."""
    aq_res, wx_res, fc_res = await asyncio.gather(
        fetch_air_quality(latitude, longitude, standard=standard),
        fetch_weather(latitude, longitude),
        fetch_air_quality_forecast(latitude, longitude, standard=standard, hours=24),
        return_exceptions=True,
    )

    air_quality = None if isinstance(aq_res, Exception) else aq_res
    weather = None if isinstance(wx_res, Exception) else wx_res
    forecast = None if isinstance(fc_res, Exception) else fc_res

    if air_quality is None and weather is None:
        raise HTTPException(
            status_code=502,
            detail="Unable to load live air quality and weather data right now.",
        )

    alerts = []
    if air_quality is not None and session_id:
        profile = db_manager.get_user_profile(session_id)
        history = db_manager.get_history(session_id, limit=2)
        prev_list = history.get("pollution_history") or []
        previous_reading = prev_list[0] if prev_list else None
        latest_plan = db_manager.get_latest_plan(session_id)
        alerts = [
            a.model_dump()
            for a in evaluate_alerts(
                air_quality=air_quality,
                forecast=forecast,
                profile=profile,
                previous_reading=previous_reading,
                latest_plan=latest_plan,
                standard=standard,
            )
        ]

        record_air_quality_observation(
            session_id=session_id,
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            standard=standard,
            air_quality=air_quality,
        )

    return {
        "air_quality": air_quality,
        "weather": weather,
        "forecast": forecast,
        "alerts": alerts,
    }


@router.get("/air-quality", response_model=AirQualityResponse)
async def get_air_quality(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI"),
    session_id: Optional[str] = Query(default=None, pattern=r"^[A-Za-z0-9_-]{3,120}$"),
    location_name: Optional[str] = Query(default=None, max_length=200),
):
    """Fetch current air quality metrics and record an observation if session_id is supplied."""
    try:
        data = await fetch_air_quality(latitude, longitude, standard=standard)
        record_air_quality_observation(
            session_id=session_id,
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            standard=standard,
            air_quality=data,
        )
        return data
    except ExternalAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/weather", response_model=WeatherResponse)
async def get_weather(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    """Fetch current local weather metrics with automatic backup provider fallback."""
    try:
        return await fetch_weather(latitude, longitude)
    except ExternalAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/air-quality/forecast", response_model=AirQualityForecastResponse)
async def get_air_quality_forecast(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI"),
    hours: int = Query(24, ge=6, le=48),
):
    """Fetch hourly air quality and weather forecast trend points."""
    try:
        return await fetch_air_quality_forecast(
            latitude, longitude, standard=standard, hours=hours
        )
    except ExternalAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/locations/search", response_model=List[LocationResult])
async def search_location_endpoint(
    q: str = Query(..., min_length=2, max_length=150),
    limit: int = Query(10, ge=1, le=15),
):
    """Search global cities, towns, and villages using GeoNames and Nominatim."""
    try:
        return await search_locations(q, limit=limit)
    except ExternalAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/locations/reverse", response_model=LocationResult)
async def reverse_location_endpoint(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    """Reverse-geocode latitude and longitude into a human-readable place name."""
    return await reverse_geocode(latitude, longitude)

