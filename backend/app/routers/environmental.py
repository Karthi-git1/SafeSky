"""Air quality, weather, forecast, and geocoding endpoints.

This module provides RESTful API endpoints for:
- Current air quality monitoring with both US EPA and Indian CPCB AQI standards
- Real-time weather conditions with automatic provider fallback
- 24-48 hour hourly air quality and weather forecasts
- Global location search (cities, towns, villages)
- Reverse geocoding for coordinate-to-location conversion
- Comprehensive environment overview with parallel data fetching

All endpoints include proper error handling, input validation, and automatic
fallback mechanisms for maximum reliability.
"""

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
    latitude: float = Query(..., ge=-90, le=90, description="Latitude coordinate (-90 to 90)"),
    longitude: float = Query(..., ge=-180, le=180, description="Longitude coordinate (-180 to 180)"),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI", description="Air quality index standard"),
    session_id: Optional[str] = Query(default=None, pattern=r"^[A-Za-z0-9_-]{3,120}$", description="User session identifier"),
    location_name: Optional[str] = Query(default=None, max_length=200, description="Human-readable location name"),
):
    """Fetch comprehensive environmental overview with parallel data fetching.
    
    This endpoint fetches air quality, weather, 24-hour forecast, and personalized
    alerts in a single optimized request using parallel async calls. If a user
    session is provided, the system records the observation and evaluates alerts
    based on user profile and history.
    
    Args:
        latitude: Latitude coordinate (-90 to 90 degrees)
        longitude: Longitude coordinate (-180 to 180 degrees)
        standard: AQI standard to use (US_AQI or CPCB_AQI)
        session_id: Optional user session ID for personalized alerts
        location_name: Optional human-readable location name
        
    Returns:
        Dictionary containing:
            - air_quality: Current AQI and pollutant levels (or None if unavailable)
            - weather: Current weather conditions (or None if unavailable)
            - forecast: 24-hour hourly forecast (or None if unavailable)
            - alerts: List of personalized health alerts (empty if no session)
            
    Raises:
        HTTPException: 502 if both air quality and weather APIs fail
        
    Example:
        GET /api/environment/overview?latitude=40.7128&longitude=-74.0060&standard=US_AQI
    """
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
    latitude: float = Query(..., ge=-90, le=90, description="Latitude coordinate (-90 to 90)"),
    longitude: float = Query(..., ge=-180, le=180, description="Longitude coordinate (-180 to 180)"),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI", description="Air quality index standard"),
    session_id: Optional[str] = Query(default=None, pattern=r"^[A-Za-z0-9_-]{3,120}$", description="User session identifier"),
    location_name: Optional[str] = Query(default=None, max_length=200, description="Location name for recording"),
):
    """Fetch current air quality and pollutant levels for specified coordinates.
    
    Returns real-time air quality index (AQI) using either US EPA or Indian CPCB
    standard, along with individual pollutant concentrations (PM2.5, PM10, O3,
    NO2, SO2, CO). Optionally records the observation to user history.
    
    Args:
        latitude: Latitude coordinate (-90 to 90 degrees)
        longitude: Longitude coordinate (-180 to 180 degrees)
        standard: AQI calculation standard (US_AQI or CPCB_AQI)
        session_id: Optional session ID to record observation in user history
        location_name: Optional name to associate with this observation
        
    Returns:
        AirQualityResponse with AQI value, category, pollutant levels, and classifications
        
    Raises:
        HTTPException: 502 if external air quality API is unavailable
        
    Example:
        GET /api/air-quality?latitude=28.6139&longitude=77.2090&standard=CPCB_AQI
    """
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
    latitude: float = Query(..., ge=-90, le=90, description="Latitude coordinate (-90 to 90)"),
    longitude: float = Query(..., ge=-180, le=180, description="Longitude coordinate (-180 to 180)"),
):
    """Fetch current weather conditions with automatic backup provider fallback.
    
    Returns real-time weather data including temperature, humidity, wind speed,
    and weather conditions. Uses connection pooling and automatic fallback for
    maximum reliability.
    
    Args:
        latitude: Latitude coordinate (-90 to 90 degrees)
        longitude: Longitude coordinate (-180 to 180 degrees)
        
    Returns:
        WeatherResponse with temperature, humidity, wind, and weather condition
        
    Raises:
        HTTPException: 502 if weather API is unavailable
        
    Example:
        GET /api/weather?latitude=51.5074&longitude=-0.1278
    """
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
    """Fetch hourly air quality and weather forecast for the next 24-48 hours.
    
    Returns hour-by-hour AQI predictions, pollutant levels, temperature, humidity,
    and wind speed for optimal activity planning and pollution exposure management.
    
    Args:
        latitude: Latitude coordinate (-90 to 90 degrees)
        longitude: Longitude coordinate (-180 to 180 degrees)
        standard: AQI calculation standard (US_AQI or CPCB_AQI)
        hours: Forecast duration in hours (6 to 48, default 24)
        
    Returns:
        AirQualityForecastResponse with hourly forecast array and metadata
        
    Raises:
        HTTPException: 502 if forecast API is unavailable
        
    Example:
        GET /api/air-quality/forecast?latitude=19.0760&longitude=72.8777&hours=48
    """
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
    """Search for global cities, towns, and villages with automatic provider fallback.
    
    Uses GeoNames as primary source with OpenStreetMap Nominatim as backup to
    provide worldwide location search with coordinates, country codes, and
    population data where available.
    
    Args:
        q: Search query string (minimum 2 characters)
        limit: Maximum number of results to return (1 to 15, default 10)
        
    Returns:
        List of LocationResult objects with name, coordinates, and metadata
        
    Raises:
        HTTPException: 502 if both geocoding providers are unavailable
        
    Example:
        GET /api/locations/search?q=Mumbai&limit=5
    """
    try:
        return await search_locations(q, limit=limit)
    except ExternalAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/locations/reverse", response_model=LocationResult)
async def reverse_location_endpoint(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    """Convert geographic coordinates into human-readable location names.
    
    Performs reverse geocoding to transform latitude/longitude coordinates into
    readable location labels (neighborhood, city, district, country) using
    OpenStreetMap Nominatim service.
    
    Args:
        latitude: Latitude coordinate (-90 to 90 degrees)
        longitude: Longitude coordinate (-180 to 180 degrees)
        
    Returns:
        LocationResult with display name, coordinates, and location metadata
        
    Raises:
        HTTPException: 502 if reverse geocoding service is unavailable
        
    Example:
        GET /api/locations/reverse?latitude=40.7128&longitude=-74.0060
        Returns: "New York, United States"
    """
    return await reverse_geocode(latitude, longitude)

