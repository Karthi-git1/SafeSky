"""User profile, onboarding, history, and real-time alerts routes.

This module handles user preferences and personalized notifications:
- Non-sensitive household profile storage (family, occupation, preferences)
- Pollution reading and commute calculation history tracking
- Real-time alert evaluation based on live data and forecast trends
- Session-based storage with privacy-first approach (no authentication)

Alerts include threshold crossings, forecast spikes, sensitive group warnings,
and plan staleness reminders, all derived from actual measurements.
"""

from typing import List, Literal, Optional
from fastapi import APIRouter, Query

from app.database import db_manager
from app.schemas.profile import AlertItem, UserProfilePayload
from app.services.alerts_service import evaluate_alerts
from app.services.environmental_api import (
    ExternalAPIError,
    fetch_air_quality,
    fetch_air_quality_forecast,
)

router = APIRouter(prefix="/api", tags=["Profile & Alerts"])


@router.get("/profile")
async def get_profile(session_id: str = Query(..., min_length=3, max_length=120)):
    """Retrieve stored household preferences for a session.
    
    Returns user profile including family details, occupation, transport preferences,
    environmental concerns, and default location settings.
    
    Args:
        session_id: User session identifier (3-120 characters)
        
    Returns:
        Dictionary with found flag, profile data, and storage_mode indicator
        
    Example:
        GET /api/profile?session_id=user123
    """
    profile = db_manager.get_user_profile(session_id)
    return {
        "found": profile is not None,
        "profile": profile,
        "storage_mode": db_manager.storage_mode,
    }


@router.post("/profile")
async def save_profile(payload: UserProfilePayload):
    """Create or update non-sensitive household air quality preferences.
    
    Stores or updates user profile including family composition, occupation,
    transport preferences, exercise habits, and environmental concerns for
    personalized guidance and alert generation.
    
    Args:
        payload: UserProfilePayload with session_id and profile fields
        
    Returns:
        Dictionary with saved flag, updated profile, and storage_mode indicator
        
    Example:
        POST /api/profile
        {"session_id": "user123", "has_children": true, "occupation": "outdoor_worker", ...}
    """
    saved = db_manager.upsert_user_profile(
        payload.session_id,
        payload.model_dump(exclude={"session_id"}),
    )
    return {
        "saved": True,
        "profile": saved,
        "storage_mode": db_manager.storage_mode,
    }


@router.get("/history")
async def get_user_history(
    session_id: str = Query(..., min_length=3, max_length=120),
    limit: int = Query(20, ge=1, le=50),
):
    """Return logged pollution readings, commute calculations, and saved daily plans.
    
    Retrieves user's historical data including timestamped air quality observations,
    environmental impact calculations, and generated daily plans for trend analysis
    and progress tracking.
    
    Args:
        session_id: User session identifier (3-120 characters)
        limit: Maximum number of history items per category (1-50, default 20)
        
    Returns:
        Dictionary with pollution_history, activity_log, and daily_plans arrays
        
    Example:
        GET /api/history?session_id=user123&limit=10
    """
    return db_manager.get_history(session_id, limit=limit)


@router.get("/alerts", response_model=List[AlertItem])
async def get_alerts(
    session_id: str = Query(..., min_length=3, max_length=120),
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI"),
):
    """Evaluate real-data threshold, forecast, and household air quality alerts.
    
    Generates personalized alerts based on:
    - Current AQI threshold crossings for sensitive groups
    - AQI worsening compared to previous readings
    - Forecasted pollution spikes in next 12 hours
    - Stale daily plan needing refresh
    
    Args:
        session_id: User session identifier for profile and history lookup
        latitude: Current latitude coordinate (-90 to 90 degrees)
        longitude: Current longitude coordinate (-180 to 180 degrees)
        standard: AQI calculation standard (US_AQI or CPCB_AQI)
        
    Returns:
        List of AlertItem objects with severity, title, message, reason, and timestamp
        
    Example:
        GET /api/alerts?session_id=user123&latitude=28.6139&longitude=77.2090
    """
    try:
        aq = await fetch_air_quality(latitude, longitude, standard=standard)
    except ExternalAPIError:
        return []

    forecast = None
    try:
        forecast = await fetch_air_quality_forecast(latitude, longitude, standard=standard, hours=16)
    except ExternalAPIError:
        forecast = None

    profile = db_manager.get_user_profile(session_id)
    history = db_manager.get_history(session_id, limit=2)
    prev_list = history.get("pollution_history") or []
    previous_reading: Optional[dict] = prev_list[0] if prev_list else None
    latest_plan = db_manager.get_latest_plan(session_id)

    return evaluate_alerts(
        air_quality=aq,
        forecast=forecast,
        profile=profile,
        previous_reading=previous_reading,
        latest_plan=latest_plan,
        standard=standard,
    )

