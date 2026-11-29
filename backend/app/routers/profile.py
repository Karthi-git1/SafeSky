"""User profile, onboarding, history, and real-time alerts routes."""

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
    """Retrieve stored household preferences for a session."""
    profile = db_manager.get_user_profile(session_id)
    return {
        "found": profile is not None,
        "profile": profile,
        "storage_mode": db_manager.storage_mode,
    }


@router.post("/profile")
async def save_profile(payload: UserProfilePayload):
    """Create or update household environmental preferences for a session."""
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
    """Fetch recent air quality observations, commute calculations, and saved plans."""
    return db_manager.get_history(session_id, limit=limit)


@router.get("/alerts", response_model=List[AlertItem])
async def get_alerts(
    session_id: str = Query(..., min_length=3, max_length=120),
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    standard: Literal["US_AQI", "CPCB_AQI"] = Query("US_AQI"),
):
    """Evaluate real-data threshold, forecast, and household air quality alerts."""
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

