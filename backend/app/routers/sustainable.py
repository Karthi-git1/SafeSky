"""Sustainable Living suggestions route.

This module provides AI-powered sustainable lifestyle alternatives:
- Personalized low-emission habit suggestions based on user behavior
- Clear distinction between exposure reduction and emission reduction
- Practical steps, environmental benefits, and realistic limitations
- Considers current air quality for activity timing recommendations
- Never fabricates emission savings numbers (refers to Impact Tracker)

All suggestions balance environmental impact with air quality exposure
concerns, recognizing that sustainable choices must remain safe choices.
"""

from datetime import datetime, timezone
from fastapi import APIRouter

from app.schemas.sustainable import (
    SustainableAlternative,
    SustainableContent,
    SustainableRequest,
    SustainableResponse,
)
from app.services.context_builder import gather_environmental_context
from app.services.groq_service import AIServiceError, call_groq_json
from app.services.prompts import build_sustainable_prompt

router = APIRouter(prefix="/api/sustainable", tags=["Sustainable Living"])


@router.post("/suggestions", response_model=SustainableResponse)
async def get_sustainable_suggestions(payload: SustainableRequest):
    """Generate personalized low-emission alternatives separating exposure from emissions.
    
    Creates AI-powered sustainable living suggestions tailored to user's current habits,
    clearly distinguishing between reducing personal pollution exposure and reducing
    community emissions. Provides practical steps, environmental benefits, and
    realistic limitations including AQI-aware precautions.
    
    Args:
        payload: SustainableRequest with session_id, habits, and optional context
        
    Returns:
        SustainableResponse with AI-generated suggestions or error details if unavailable
        
    Example:
        POST /api/sustainable/suggestions
        {"session_id": "user123", "selected_habits": ["daily_car_commute"], ...}
    """
    context = await gather_environmental_context(
        session_id=payload.session_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        aqi_standard=payload.aqi_standard,
        include_forecast=False,
    )
    now_iso = datetime.now(timezone.utc).isoformat()

    system_prompt = build_sustainable_prompt(
        context_payload=context,
        selected_habits=payload.selected_habits,
        custom_context=payload.custom_context,
    )

    try:
        raw_json, model_used = await call_groq_json(
            system_prompt,
            [{"role": "user", "content": "Generate personalized sustainable lifestyle alternatives."}],
            temperature=0.35,
            max_tokens=2000,
        )
        suggestions = SustainableContent(
            summary=raw_json.get("summary") or "",
            exposure_vs_emissions_overview=raw_json.get("exposure_vs_emissions_overview") or "",
            alternatives=[
                SustainableAlternative(**item)
                for item in (raw_json.get("alternatives") or [])[:8]
            ],
        )
    except AIServiceError as exc:
        return SustainableResponse(
            ai_available=False,
            model_used=None,
            suggestions=None,
            error_detail=str(exc),
            generated_at=now_iso,
        )

    return SustainableResponse(
        ai_available=True,
        model_used=model_used,
        suggestions=suggestions,
        generated_at=now_iso,
    )

