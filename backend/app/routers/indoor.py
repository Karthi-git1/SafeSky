"""Indoor Air Advisor and Product Guidance routes.

This module provides AI-powered indoor air quality guidance:
- Tailored ventilation strategies based on outdoor AQI vs indoor sources
- Practical action items for cooking, dust, smoke, and humidity management
- Realistic limitations of indoor plants (not a replacement for filtration)
- Product category guidance with specifications and buying criteria
- Never invents brand names, prices, or fake product recommendations

All guidance emphasizes source control, proper ventilation timing, and
mechanical filtration over unproven approaches.
"""

from datetime import datetime, timezone
from fastapi import APIRouter

from app.schemas.indoor import (
    IndoorActionItem,
    IndoorAdviceContent,
    IndoorAdviceRequest,
    IndoorAdviceResponse,
    ProductCategoryGuidance,
)
from app.services.context_builder import gather_environmental_context
from app.services.groq_service import AIServiceError, call_groq_json
from app.services.prompts import build_indoor_advisor_prompt

router = APIRouter(prefix="/api/indoor", tags=["Indoor Air Advisor"])


@router.post("/advice", response_model=IndoorAdviceResponse)
async def get_indoor_advice(payload: IndoorAdviceRequest):
    """Generate tailored indoor air quality guidance and unbiased product criteria.
    
    Creates personalized indoor air advice considering outdoor AQI, indoor pollution
    sources, room characteristics, and existing equipment. Provides ventilation timing
    recommendations, practical action items, plant limitations, and product category
    guidance with specifications (never fake brands or prices).
    
    Args:
        payload: IndoorAdviceRequest with room details, pollution sources, and equipment
        
    Returns:
        IndoorAdviceResponse with AI-generated guidance or error details if unavailable
        
    Example:
        POST /api/indoor/advice
        {"session_id": "user123", "room_description": "Kitchen with gas stove", ...}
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

    system_prompt = build_indoor_advisor_prompt(
        context_payload=context,
        room_description=payload.room_description,
        pollution_sources=payload.pollution_sources,
        has_air_purifier=payload.has_air_purifier,
        humidity_issue=payload.humidity_issue,
    )

    try:
        raw_json, model_used = await call_groq_json(
            system_prompt,
            [{"role": "user", "content": "Generate tailored indoor air quality and product category guidance."}],
            temperature=0.3,
            max_tokens=2200,
        )
        advice = IndoorAdviceContent(
            summary=raw_json.get("summary") or "",
            ventilation_guidance=raw_json.get("ventilation_guidance") or "",
            actions=[IndoorActionItem(**a) for a in (raw_json.get("actions") or [])[:6]],
            plant_limitations_note=raw_json.get("plant_limitations_note")
            or "Indoor houseplants alone cannot replace ventilation, source control, or HEPA filtration.",
            recommended_product_categories=[
                ProductCategoryGuidance(**p)
                for p in (raw_json.get("recommended_product_categories") or [])[:5]
            ],
        )
    except AIServiceError as exc:
        return IndoorAdviceResponse(
            ai_available=False,
            model_used=None,
            advice=None,
            error_detail=str(exc),
            outdoor_context=context.get("air_quality"),
            generated_at=now_iso,
        )

    return IndoorAdviceResponse(
        ai_available=True,
        model_used=model_used,
        advice=advice,
        outdoor_context=context.get("air_quality"),
        generated_at=now_iso,
    )

