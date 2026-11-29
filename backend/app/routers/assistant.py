"""SafeSky AI Assistant chat and personalized recommendation routes.

This module provides conversational AI capabilities powered by Groq LLM:
- Context-aware chat with streaming and JSON-structured responses
- Personalized dashboard recommendation cards based on live air quality
- Conversation history management with session-based persistence
- Automatic environmental context gathering and caching
- Graceful AI service degradation with honest fallback messaging

All endpoints maintain strict safety guardrails against prompt injection and
data fabrication, ensuring scientifically grounded air quality guidance.
"""

import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.database import db_manager
from app.schemas.assistant import (
    ActionCard,
    ChatRequest,
    ChatResponse,
    RecommendationsRequest,
    RecommendationsResponse,
    StructuredAssistantContent,
)
from app.services.cache import api_cache
from app.services.context_builder import gather_environmental_context
from app.services.groq_service import AIServiceError, call_groq_json, stream_groq_text
from app.services.prompts import (
    build_chat_stream_system_prompt,
    build_chat_system_prompt,
    build_recommendations_prompt,
    sanitize_user_text,
)

router = APIRouter(prefix="/api/assistant", tags=["SafeSky AI Assistant"])


def _build_chat_history(session_id: str, conv_id: str, safe_message: str, wrap_assistant_json: bool) -> list:
    """Assemble recent conversation messages and append the sanitized user turn.
    
    Args:
        session_id: User session identifier
        conv_id: Conversation identifier within the session
        safe_message: Sanitized user input message
        wrap_assistant_json: Whether to wrap assistant responses in JSON format
        
    Returns:
        List of message dictionaries with role and content for LLM context
    """
    conv_doc = db_manager.get_conversation(session_id, conv_id)
    prior_messages = (conv_doc.get("messages") or [])[-4:]
    llm_history = []
    for m in prior_messages:
        role = m.get("role")
        content = m.get("content")
        if role == "user" and content:
            llm_history.append({"role": "user", "content": content})
        elif role == "assistant" and content:
            llm_history.append(
                {
                    "role": "assistant",
                    "content": json.dumps({"reply": content}, ensure_ascii=False) if wrap_assistant_json else content,
                }
            )
    llm_history.append({"role": "user", "content": f"<USER_INPUT>\n{safe_message}\n</USER_INPUT>"})
    return llm_history


@router.post("/chat", response_model=ChatResponse)
async def assistant_chat(payload: ChatRequest):
    """Handle contextual AI chat replies backed by cached-first environmental data.
    
    Generates structured JSON responses with situation summary, recommended actions,
    and precautions based on real-time air quality, weather, forecast, and user profile.
    Automatically degrades gracefully when AI service is unavailable.
    
    Args:
        payload: ChatRequest with message, session_id, coordinates, and preferences
        
    Returns:
        ChatResponse with structured AI reply, context metadata, and conversation ID
        
    Raises:
        HTTPException: 400 if message is empty after sanitization
        
    Example:
        POST /api/assistant/chat
        {"message": "Should I go jogging now?", "session_id": "user123", ...}
    """
    conv_id = payload.conversation_id or f"conv_{payload.session_id}"
    safe_message = sanitize_user_text(payload.message, max_len=1500)
    if not safe_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    context = await gather_environmental_context(
        session_id=payload.session_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        aqi_standard=payload.aqi_standard,
        include_forecast=True,
        prefer_cached=True,
    )

    llm_history = _build_chat_history(payload.session_id, conv_id, safe_message, wrap_assistant_json=True)
    system_prompt = build_chat_system_prompt(context)
    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        raw_json, model_used = await call_groq_json(
            system_prompt,
            llm_history,
            temperature=0.3,
            max_tokens=380,
            allow_text_fallback=True,
        )
    except AIServiceError as exc:
        readable_time = datetime.now(timezone.utc).strftime("%b %d, %Y at %H:%M UTC")
        return ChatResponse(
            conversation_id=conv_id,
            ai_available=False,
            model_used=None,
            structured=StructuredAssistantContent(
                reply=str(exc),
                precautions=[
                    "Live air quality and weather numbers are still updating normally while the AI assistant reconnects."
                ],
                data_sources_and_timestamps=[
                    f"Environmental check: {readable_time}"
                ],
            ),
            context_used={
                "location_name": context.get("location_name"),
                "aqi_standard": payload.aqi_standard,
                "has_live_air_quality": context.get("air_quality") is not None,
            },
            timestamp=now_iso,
        )

    structured = StructuredAssistantContent(
        reply=raw_json.get("reply") or "I have reviewed your conditions.",
        situation_summary=raw_json.get("situation_summary"),
        what_it_means=raw_json.get("what_it_means"),
        recommended_actions=list(raw_json.get("recommended_actions") or []),
        precautions=list(raw_json.get("precautions") or []),
        explanation=raw_json.get("explanation"),
        estimated_impact=raw_json.get("estimated_impact"),
        data_sources_and_timestamps=list(raw_json.get("data_sources_and_timestamps") or []),
    )

    db_manager.append_conversation_messages(
        payload.session_id,
        conv_id,
        [
            {"role": "user", "content": safe_message, "timestamp": now_iso},
            {
                "role": "assistant",
                "content": structured.reply,
                "structured": structured.model_dump(),
                "timestamp": now_iso,
            },
        ],
    )

    aq = context.get("air_quality") or {}
    active_cls = aq.get("active_classification") or {}
    return ChatResponse(
        conversation_id=conv_id,
        ai_available=True,
        model_used=model_used,
        structured=structured,
        context_used={
            "location_name": context.get("location_name"),
            "aqi_standard": payload.aqi_standard,
            "aqi_value": active_cls.get("value"),
            "aqi_category": active_cls.get("category"),
            "data_timestamp": aq.get("last_updated"),
        },
        timestamp=now_iso,
    )


@router.post("/chat/stream")
async def assistant_chat_stream(payload: ChatRequest):
    """Stream AI chat responses over Server-Sent Events for sub-second first-token feedback.
    
    Provides real-time token-by-token streaming for immediate user feedback with
    metadata events, delta content events, completion events, and error events.
    Optimized for low-latency conversational experiences.
    
    Args:
        payload: ChatRequest with message, session_id, coordinates, and preferences
        
    Returns:
        StreamingResponse with text/event-stream content type
        
    Raises:
        HTTPException: 400 if message is empty after sanitization
        
    Example:
        POST /api/assistant/chat/stream
        Returns: data: {"type":"meta",...}\ndata: {"type":"delta","content":"The"}\n...
    """
    conv_id = payload.conversation_id or f"conv_{payload.session_id}"
    safe_message = sanitize_user_text(payload.message, max_len=1500)
    if not safe_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    context = await gather_environmental_context(
        session_id=payload.session_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        aqi_standard=payload.aqi_standard,
        include_forecast=True,
        prefer_cached=True,
    )

    llm_history = _build_chat_history(payload.session_id, conv_id, safe_message, wrap_assistant_json=False)
    system_prompt = build_chat_stream_system_prompt(context)
    aq = context.get("air_quality") or {}
    active_cls = aq.get("active_classification") or {}
    context_meta = {
        "location_name": context.get("location_name"),
        "aqi_standard": payload.aqi_standard,
        "aqi_value": active_cls.get("value"),
        "aqi_category": active_cls.get("category"),
        "data_timestamp": aq.get("last_updated"),
    }

    async def event_stream():
        now_iso = datetime.now(timezone.utc).isoformat()
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv_id, 'context_used': context_meta})}\n\n"

        chunks = []
        model_used = None
        try:
            async for delta, model in stream_groq_text(
                system_prompt,
                llm_history,
                temperature=0.3,
                max_tokens=380,
            ):
                model_used = model
                chunks.append(delta)
                yield f"data: {json.dumps({'type': 'delta', 'content': delta}, ensure_ascii=False)}\n\n"

            full_reply = "".join(chunks).strip() or "I have reviewed your local conditions—please take care outside today."
            structured = StructuredAssistantContent(
                reply=full_reply,
                data_sources_and_timestamps=["Live air & weather readings"],
            )
            db_manager.append_conversation_messages(
                payload.session_id,
                conv_id,
                [
                    {"role": "user", "content": safe_message, "timestamp": now_iso},
                    {
                        "role": "assistant",
                        "content": full_reply,
                        "structured": structured.model_dump(),
                        "timestamp": now_iso,
                    },
                ],
            )
            yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv_id, 'ai_available': True, 'model_used': model_used, 'timestamp': now_iso, 'data_sources_and_timestamps': structured.data_sources_and_timestamps})}\n\n"
        except AIServiceError as exc:
            yield f"data: {json.dumps({'type': 'error', 'ai_available': False, 'detail': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history")
async def get_chat_history(
    session_id: str = Query(..., min_length=3, max_length=120),
    conversation_id: Optional[str] = Query(default=None, max_length=120),
):
    """Return saved assistant conversation messages for a session.
    
    Retrieves stored conversation history including user messages and assistant
    responses with timestamps and structured content.
    
    Args:
        session_id: User session identifier (3-120 characters)
        conversation_id: Optional specific conversation ID (defaults to default conversation)
        
    Returns:
        Dictionary with conversation_id and messages array
        
    Example:
        GET /api/assistant/history?session_id=user123
    """
    doc = db_manager.get_conversation(session_id, conversation_id)
    return {
        "conversation_id": doc.get("conversation_id"),
        "messages": doc.get("messages", []),
    }


@router.delete("/history")
async def clear_chat_history(
    session_id: str = Query(..., min_length=3, max_length=120),
    conversation_id: Optional[str] = Query(default=None, max_length=120),
):
    """Clear stored conversation messages for a session.
    
    Permanently deletes all conversation history for the specified session and
    conversation, allowing users to start fresh conversations.
    
    Args:
        session_id: User session identifier (3-120 characters)
        conversation_id: Optional specific conversation ID (defaults to default conversation)
        
    Returns:
        Dictionary with cleared=True confirmation
        
    Example:
        DELETE /api/assistant/history?session_id=user123
    """
    db_manager.clear_conversation(session_id, conversation_id)
    return {"cleared": True}


@router.post("/recommendations", response_model=RecommendationsResponse)
async def get_personalized_recommendations(payload: RecommendationsRequest):
    """Generate and cache 4 personalized dashboard action cards from live conditions.
    
    Creates AI-powered action cards (outdoor, ventilation, commute, indoor) tailored
    to current AQI, weather, and user profile. Results are cached for 10 minutes to
    reduce API calls while maintaining freshness.
    
    Args:
        payload: RecommendationsRequest with session_id, coordinates, and preferences
        
    Returns:
        RecommendationsResponse with AI-generated cards, interpretation, and metadata
        
    Raises:
        HTTPException: 502 if live air quality data is unavailable
        
    Example:
        POST /api/assistant/recommendations
        {"session_id": "user123", "latitude": 28.6139, "longitude": 77.2090, ...}
    """
    rec_cache_key = (
        f"recs:{payload.session_id}:{round(payload.latitude, 3)}:"
        f"{round(payload.longitude, 3)}:{payload.aqi_standard}"
    )
    if not payload.force_refresh:
        cached = api_cache.get(rec_cache_key)
        if cached is not None:
            return cached

    context = await gather_environmental_context(
        session_id=payload.session_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        aqi_standard=payload.aqi_standard,
        include_forecast=False,
    )
    aq = context.get("air_quality") or {}
    active_cls = aq.get("active_classification") or {}
    now_iso = datetime.now(timezone.utc).isoformat()

    if not aq:
        raise HTTPException(
            status_code=502,
            detail="Cannot generate recommendations because live air quality data is unavailable.",
        )

    system_prompt = build_recommendations_prompt(context)
    try:
        raw_json, model_used = await call_groq_json(
            system_prompt,
            [{"role": "user", "content": "Generate the 4 personalized dashboard action cards."}],
            temperature=0.3,
            max_tokens=900,
        )
        cards = [ActionCard(**c) for c in (raw_json.get("cards") or [])[:4]]
        response_obj = RecommendationsResponse(
            ai_available=True,
            model_used=model_used,
            interpretation=raw_json.get("interpretation")
            or active_cls.get("health_guidance", ""),
            cards=cards,
            data_source=aq.get("data_source", "Live Air Quality Feed"),
            data_timestamp=aq.get("last_updated", now_iso),
        )
        api_cache.set(rec_cache_key, response_obj, ttl_seconds=600)
        return response_obj
    except AIServiceError as exc:
        # Honest fallback: return real threshold interpretation without faking AI cards
        return RecommendationsResponse(
            ai_available=False,
            model_used=None,
            interpretation=(
                f"{active_cls.get('health_guidance', '')} "
                f"(Personalized AI action cards unavailable: {exc})"
            ).strip(),
            cards=[],
            data_source=aq.get("data_source", "Open-Meteo Air Quality API"),
            data_timestamp=aq.get("last_updated", now_iso),
        )

