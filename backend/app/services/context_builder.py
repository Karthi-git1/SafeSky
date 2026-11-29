"""Shared environmental & user context builder for AI modules.

This module assembles comprehensive environmental context for AI features:
- Fetches live air quality, weather, and forecast data with caching
- Records AQI observations to user history for alert generation
- Sanitizes user profiles for AI consumption (strips internal IDs)
- Builds compact hourly forecast summaries with cleanest/peak identification
- Handles parallel async data fetching with graceful error accumulation

All context gathering respects privacy (session-based, no authentication)
and provides transparent data source attribution.
"""

import asyncio
import logging
from typing import Any, Dict, Optional

from app.database import db_manager
from app.services.aqi_standards import AqiStandard
from app.services.environmental_api import (
    ExternalAPIError,
    fetch_air_quality,
    fetch_air_quality_forecast,
    fetch_weather,
    get_cached_environmental_snapshot,
)

logger = logging.getLogger("safesky.context")


def record_air_quality_observation(
    session_id: Optional[str],
    latitude: float,
    longitude: float,
    location_name: Optional[str],
    standard: AqiStandard,
    air_quality: Dict[str, Any],
) -> None:
    """Persist a compact air-quality observation for session trend & alert comparison.
    
    Logs AQI reading to user's pollution history for detecting worsening conditions,
    sensitive group alerts, and historical trend analysis.
    
    Args:
        session_id: User session identifier (skips recording if None)
        latitude: Observation latitude coordinate
        longitude: Observation longitude coordinate
        location_name: Human-readable location name
        standard: AQI standard used for classification
        air_quality: Complete air quality response dictionary
    """
    if not session_id:
        return
    active_cls = air_quality.get("active_classification") or {}
    db_manager.log_pollution_reading(
        session_id,
        {
            "latitude": round(float(latitude), 3),
            "longitude": round(float(longitude), 3),
            "location_name": location_name or f"{latitude:.3f}, {longitude:.3f}",
            "aqi_standard": standard,
            "aqi_value": active_cls.get("value"),
            "category": active_cls.get("category"),
            "severity_level": active_cls.get("severity_level", 0),
            "pm2_5": (air_quality.get("pollutants") or {}).get("pm2_5"),
            "pm10": (air_quality.get("pollutants") or {}).get("pm10"),
            "data_source": air_quality.get("data_source"),
        },
    )


def sanitize_profile_for_ai(profile: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Strip internal/database identifiers and keep only relevant lifestyle preferences.
    
    Args:
        profile: Raw user profile dictionary from database
        
    Returns:
        Sanitized profile with only AI-relevant fields or None if no profile
    """
    if not profile:
        return None
    fields = [
        "display_name",
        "city",
        "aqi_standard",
        "family_size",
        "has_children",
        "has_elderly",
        "occupation",
        "transport_preferences",
        "outdoor_exercise_habits",
        "has_air_purifier",
        "environmental_concerns",
    ]
    return {k: profile[k] for k in fields if profile.get(k) not in (None, [], "")}


def _build_hourly_forecast_summary(forecast_data: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize 24h forecast into cleanest/peak slots and 3-hour samples.
    
    Args:
        forecast_data: Full hourly forecast response with 24-hour array
        
    Returns:
        Dictionary with cleanest_hour, peak_hour, and slots_3h (8 samples)
    """
    hourly = forecast_data.get("hourly") or []
    sampled = [
        {
            "time": h["time"][-5:],
            "aqi": h["active_aqi"],
            "cat": h["active_category"],
            "pm2_5": h["pm2_5"],
            "o3": h.get("ozone"),
            "temp": h["temperature_c"],
            "wind": h["wind_speed_kmh"],
        }
        for h in hourly[:24:3]
    ]
    valid_pts = [h for h in hourly[:24] if h.get("active_aqi") is not None]
    cleanest = min(valid_pts, key=lambda h: h["active_aqi"], default=None)
    peak = max(valid_pts, key=lambda h: h["active_aqi"], default=None)
    return {
        "cleanest_hour": (
            {"time": cleanest["time"][-5:], "aqi": cleanest["active_aqi"], "cat": cleanest["active_category"]}
            if cleanest
            else None
        ),
        "peak_hour": (
            {"time": peak["time"][-5:], "aqi": peak["active_aqi"], "cat": peak["active_category"]}
            if peak
            else None
        ),
        "slots_3h": sampled,
    }


async def gather_environmental_context(
    session_id: str,
    latitude: Optional[float],
    longitude: Optional[float],
    location_name: Optional[str],
    aqi_standard: AqiStandard,
    include_forecast: bool = False,
    prefer_cached: bool = False,
) -> Dict[str, Any]:
    """Assemble live air quality, weather, optional forecast, and profile context.
    
    Fetches or retrieves cached environmental data, optionally including 24-hour
    forecast. Falls back to profile coordinates if not provided. Records air quality
    observations to user history. Returns comprehensive context dictionary for AI.
    
    Args:
        session_id: User session identifier for profile and history
        latitude: Optional current latitude (uses profile default if None)
        longitude: Optional current longitude (uses profile default if None)
        location_name: Optional human-readable location name
        aqi_standard: AQI standard to use (US_AQI or CPCB_AQI)
        include_forecast: Whether to fetch 24-hour hourly forecast
        prefer_cached: Whether to prefer cached data over live fetches
        
    Returns:
        Dictionary containing:
            - location_name: Resolved location identifier
            - coordinates: Latitude/longitude dictionary or None
            - active_aqi_standard: Active standard identifier
            - user_profile: Sanitized user profile or None
            - air_quality: Live AQI data or None if unavailable
            - weather: Live weather data or None if unavailable
            - hourly_forecast_summary: Forecast summary or None if not requested
            - data_errors: List of error messages for unavailable data
            
    Example:
        >>> context = await gather_environmental_context("user123", 28.6, 77.2, None, "CPCB_AQI", True)
        >>> context["air_quality"]["active_classification"]["category"]
        'Moderate'
    """
    profile = db_manager.get_user_profile(session_id)
    lat = latitude if latitude is not None else (profile.get("latitude") if profile else None)
    lon = longitude if longitude is not None else (profile.get("longitude") if profile else None)
    loc_name = location_name or (profile.get("city") if profile else None)

    context: Dict[str, Any] = {
        "location_name": loc_name or "Selected coordinates",
        "coordinates": {"latitude": lat, "longitude": lon} if lat is not None and lon is not None else None,
        "active_aqi_standard": aqi_standard,
        "user_profile": sanitize_profile_for_ai(profile),
        "air_quality": None,
        "weather": None,
        "hourly_forecast_summary": None,
        "data_errors": [],
    }

    if lat is None or lon is None:
        context["data_errors"].append("No location coordinates selected yet.")
        return context

    cached = (
        get_cached_environmental_snapshot(lat, lon, standard=aqi_standard, hours=24)
        if prefer_cached
        else {}
    )

    aq_cached = cached.get("air_quality")
    wx_cached = cached.get("weather")
    fc_cached = cached.get("forecast")

    task_map: Dict[str, Any] = {}
    if aq_cached is None:
        task_map["air_quality"] = fetch_air_quality(lat, lon, standard=aqi_standard)
    if wx_cached is None:
        task_map["weather"] = fetch_weather(lat, lon)
    if include_forecast and fc_cached is None and not prefer_cached:
        task_map["forecast"] = fetch_air_quality_forecast(lat, lon, standard=aqi_standard, hours=24)

    fetched: Dict[str, Any] = {}
    if task_map:
        keys = list(task_map.keys())
        raw_results = await asyncio.gather(*task_map.values(), return_exceptions=True)
        fetched = dict(zip(keys, raw_results))

    aq_result = aq_cached if aq_cached is not None else fetched.get("air_quality")
    if isinstance(aq_result, Exception):
        logger.warning("Air quality context unavailable: %s", aq_result)
        context["data_errors"].append(f"Air quality unavailable: {aq_result}")
    elif aq_result is not None:
        context["air_quality"] = aq_result
        if aq_cached is None:
            record_air_quality_observation(
                session_id=session_id,
                latitude=lat,
                longitude=lon,
                location_name=context["location_name"],
                standard=aqi_standard,
                air_quality=aq_result,
            )

    wx_result = wx_cached if wx_cached is not None else fetched.get("weather")
    if isinstance(wx_result, Exception):
        logger.warning("Weather context unavailable: %s", wx_result)
        context["data_errors"].append(f"Weather unavailable: {wx_result}")
    elif wx_result is not None:
        context["weather"] = wx_result

    if include_forecast:
        fc_result = fc_cached if fc_cached is not None else fetched.get("forecast")
        if isinstance(fc_result, Exception):
            logger.warning("Forecast context unavailable: %s", fc_result)
            context["data_errors"].append(f"Forecast unavailable: {fc_result}")
        elif fc_result is not None:
            context["hourly_forecast_summary"] = _build_hourly_forecast_summary(fc_result)

    return context

