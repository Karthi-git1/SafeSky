"""Smart Daily Planner routes backed by hourly forecasts and Groq AI."""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query

from app.database import db_manager
from app.schemas.planner import (
    DailyPlanContent,
    PlannerActivity,
    PlannerRequest,
    PlannerResponse,
)
from app.services.context_builder import gather_environmental_context
from app.services.groq_service import AIServiceError, call_groq_json
from app.services.prompts import build_planner_prompt

router = APIRouter(prefix="/api/planner", tags=["Smart Daily Planner"])


@router.post("/generate", response_model=PlannerResponse)
async def generate_daily_plan(payload: PlannerRequest):
    """Build a Morning, Afternoon, and Evening plan backed by 24-hour forecasts."""
    context = await gather_environmental_context(
        session_id=payload.session_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        aqi_standard=payload.aqi_standard,
        include_forecast=True,
    )
    now_iso = datetime.now(timezone.utc).isoformat()
    loc_name = context.get("location_name") or "Selected location"

    if not context.get("hourly_forecast_summary"):
        raise HTTPException(
            status_code=502,
            detail="Hourly forecast data is unavailable right now; cannot build forecast-backed daily plan.",
        )

    system_prompt = build_planner_prompt(context, payload.focus_notes)
    try:
        raw_json, model_used = await call_groq_json(
            system_prompt,
            [{"role": "user", "content": "Generate my forecast-backed Smart Daily Plan."}],
            temperature=0.35,
            max_tokens=2000,
        )
        plan = DailyPlanContent(
            summary=raw_json.get("summary") or "Daily plan based on current hourly forecast.",
            morning=[PlannerActivity(**a) for a in (raw_json.get("morning") or [])[:3]],
            afternoon=[PlannerActivity(**a) for a in (raw_json.get("afternoon") or [])[:3]],
            evening=[PlannerActivity(**a) for a in (raw_json.get("evening") or [])[:3]],
            forecast_window_note=raw_json.get("forecast_window_note")
            or "Time windows are derived from Open-Meteo 24-hour forecasts.",
        )
    except AIServiceError as exc:
        return PlannerResponse(
            ai_available=False,
            model_used=None,
            location_name=loc_name,
            aqi_standard=payload.aqi_standard,
            plan=None,
            error_detail=str(exc),
            generated_at=now_iso,
            data_source="Open-Meteo Air Quality & Weather APIs",
        )

    db_manager.save_daily_plan(
        payload.session_id,
        {
            "location_name": loc_name,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "aqi_standard": payload.aqi_standard,
            "model_used": model_used,
            "plan": plan.model_dump(),
        },
    )

    return PlannerResponse(
        ai_available=True,
        model_used=model_used,
        location_name=loc_name,
        aqi_standard=payload.aqi_standard,
        plan=plan,
        generated_at=now_iso,
        data_source="Open-Meteo Air Quality & Weather APIs",
    )


@router.get("/latest")
async def get_latest_plan(session_id: str = Query(..., min_length=3, max_length=120)):
    """Retrieve the latest saved daily plan for a session."""
    latest = db_manager.get_latest_plan(session_id)
    return {"plan_record": latest}

