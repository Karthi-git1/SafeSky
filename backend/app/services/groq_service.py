"""Groq AI client service with pooled IPv4 transport, model fallback, and JSON validation.

This module provides reliable Groq LLM integration with production features:
- Persistent HTTP connection pooling with IPv4 preference for low latency
- Automatic model fallback when configured model is unavailable
- JSON response validation with markdown fence tolerance
- Streaming text generation for sub-second first-token delivery
- Graceful error handling with user-friendly messages (no internal jargon)
- Structured JSON mode with automatic plain-text fallback

All AI errors are caught and converted to honest, non-technical messages that
preserve transparency about service availability without exposing internals.
"""

import json
import logging
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from groq import AsyncGroq, GroqError, NotFoundError
import httpx

from app.config import get_settings

logger = logging.getLogger("safesky.groq")

PREFERRED_FALLBACK_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

_shared_groq_client: Optional[AsyncGroq] = None
_shared_groq_key: Optional[str] = None
_shared_groq_http: Optional[httpx.AsyncClient] = None


def _get_groq_client(api_key: str, timeout_seconds: float) -> AsyncGroq:
    """Reuse a persistent IPv4-preferred AsyncGroq client for fast TLS keep-alive.
    
    Args:
        api_key: Groq API authentication key
        timeout_seconds: Request timeout in seconds
        
    Returns:
        Configured AsyncGroq client with persistent HTTP connection pool
    """
    global _shared_groq_client, _shared_groq_key, _shared_groq_http
    if (
        _shared_groq_client is None
        or _shared_groq_key != api_key
        or _shared_groq_http is None
        or _shared_groq_http.is_closed
    ):
        transport = httpx.AsyncHTTPTransport(local_address="0.0.0.0", retries=1)
        _shared_groq_http = httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(timeout_seconds, connect=10.0),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
        _shared_groq_client = AsyncGroq(
            api_key=api_key,
            timeout=timeout_seconds,
            http_client=_shared_groq_http,
        )
        _shared_groq_key = api_key
    return _shared_groq_client


async def close_groq_client() -> None:
    """Close the shared Groq HTTPX transport gracefully on application shutdown.
    
    Should be called in FastAPI shutdown event handler to properly release
    connection pool resources.
    """
    global _shared_groq_client, _shared_groq_http
    if _shared_groq_http is not None and not _shared_groq_http.is_closed:
        await _shared_groq_http.aclose()
    _shared_groq_client = None
    _shared_groq_http = None


class AIServiceError(Exception):
    """Raised when the AI service is unconfigured, times out, or returns invalid output.
    
    Attributes:
        status_code: HTTP status code to return (default 503 Service Unavailable)
    """

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Parse JSON from model output, tolerating accidental markdown fences or reasoning text.
    
    Args:
        raw_text: Raw model output potentially containing JSON
        
    Returns:
        Parsed JSON dictionary
        
    Raises:
        json.JSONDecodeError: If no valid JSON object found
    """
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.S)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]
    return json.loads(cleaned)


async def _pick_fallback_model(client: AsyncGroq, failed_model: str) -> Optional[str]:
    """Query accessible chat models and select a working fallback if configured model is unavailable.
    
    Args:
        client: Configured AsyncGroq client
        failed_model: Model identifier that failed or is unavailable
        
    Returns:
        Alternative model identifier or None if no suitable fallback found
    """
    try:
        models_resp = await client.models.list()
        available_ids = [m.id for m in (models_resp.data or []) if getattr(m, "id", None)]
    except Exception as exc:
        logger.warning("Could not list available AI models: %s", exc)
        return None

    for candidate in PREFERRED_FALLBACK_MODELS:
        if candidate != failed_model and candidate in available_ids:
            return candidate

    excluded_keywords = ("whisper", "guard", "orpheus", "tts", "embed")
    for mid in available_ids:
        if mid != failed_model and not any(kw in mid.lower() for kw in excluded_keywords):
            return mid
    return None


async def _create_completion(
    client: AsyncGroq,
    model_name: str,
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int,
):
    """Request a JSON-formatted completion with automatic plain-completion fallback.
    
    Args:
        client: Configured AsyncGroq client
        model_name: Model identifier to use
        messages: Chat message history
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum response length
        
    Returns:
        ChatCompletion response object
        
    Raises:
        NotFoundError: If model not accessible (triggers fallback in caller)
        GroqError: Other API errors
    """
    try:
        return await client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
    except NotFoundError:
        raise
    except GroqError as exc:
        logger.warning("Structured JSON mode failed (%s); retrying standard completion.", exc)
        return await client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )


async def call_groq_json(
    system_prompt: str,
    user_messages: List[Dict[str, str]],
    temperature: float = 0.35,
    max_tokens: int = 1600,
    allow_text_fallback: bool = False,
) -> Tuple[Dict[str, Any], str]:
    """Call AI chat completions and validate JSON response without exposing technical internals.
    
    Performs complete AI request lifecycle: configuration validation, model fallback,
    JSON parsing, and error handling. All errors are converted to user-friendly messages
    that never expose API provider names, model IDs, or technical stack details.
    
    Args:
        system_prompt: System instructions defining AI behavior and output format
        user_messages: List of user/assistant message dictionaries
        temperature: Sampling temperature for response variation (0.0-2.0, default 0.35)
        max_tokens: Maximum response length in tokens (default 1600)
        allow_text_fallback: If True, return plain text wrapped in {"reply":...} on parse error
        
    Returns:
        Tuple of (parsed_json_dict, model_name_used)
        
    Raises:
        AIServiceError: If service unconfigured, unavailable, or returns invalid output
        
    Example:
        >>> json_resp, model = await call_groq_json(prompt, messages, temperature=0.3)
        >>> json_resp["cards"][0]["title"]
        'Check Air Quality Before Exercise'
    """
    settings = get_settings()
    if not settings.has_valid_groq_key:
        raise AIServiceError(
            "SafeSky AI assistant is not yet activated in this environment. Live air and weather readings remain available.",
            status_code=503,
        )

    client = _get_groq_client(settings.groq_api_key.strip(), settings.groq_timeout_seconds)

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    messages.extend(user_messages)

    model_name = settings.groq_model
    try:
        try:
            completion = await _create_completion(
                client, model_name, messages, temperature, max_tokens
            )
        except NotFoundError as not_found_exc:
            logger.warning("Configured model '%s' not accessible (%s); attempting fallback.", model_name, not_found_exc)
            fallback_model = await _pick_fallback_model(client, model_name)
            if not fallback_model:
                raise not_found_exc
            logger.info("Switching to available AI model '%s'.", fallback_model)
            model_name = fallback_model
            completion = await _create_completion(
                client, model_name, messages, temperature, max_tokens
            )
    except AIServiceError:
        raise
    except Exception as exc:
        logger.error("AI completion request failed (%s): %s", model_name, exc)
        raise AIServiceError(
            "SafeSky AI is temporarily unable to answer right now. Please try again in a moment.",
            status_code=503,
        ) from exc

    content: Optional[str] = (
        completion.choices[0].message.content if completion.choices else None
    )
    if not content:
        raise AIServiceError(
            "SafeSky AI returned an empty response. Please try asking again.",
            status_code=502,
        )

    try:
        parsed = _extract_json_object(content)
        return parsed, model_name
    except (json.JSONDecodeError, ValueError) as exc:
        if allow_text_fallback and content.strip():
            logger.info("Returning clean text fallback for conversational reply from '%s'.", model_name)
            return {"reply": content.strip()}, model_name
        logger.error("Failed to parse AI JSON output from '%s': %s", model_name, exc)
        raise AIServiceError(
            "SafeSky AI had trouble formatting that answer. Please try asking again.",
            status_code=502,
        ) from exc


async def stream_groq_text(
    system_prompt: str,
    user_messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 380,
) -> AsyncIterator[Tuple[str, str]]:
    """Stream conversational Markdown chunks directly from Groq for low-latency chat.
    
    Provides token-by-token streaming for immediate user feedback in chat interfaces.
    Each chunk yields both content delta and model name for complete tracking.
    
    Args:
        system_prompt: System instructions defining conversational behavior
        user_messages: List of user/assistant message dictionaries
        temperature: Sampling temperature (0.0-2.0, default 0.3 for consistency)
        max_tokens: Maximum response length in tokens (default 380 for chat)
        
    Yields:
        Tuples of (content_delta_string, model_name_used)
        
    Raises:
        AIServiceError: If service unconfigured or unavailable
        
    Example:
        >>> async for delta, model in stream_groq_text(prompt, messages):
        ...     print(delta, end='', flush=True)
        The air quality today is Moderate...
    """
    settings = get_settings()
    if not settings.has_valid_groq_key:
        raise AIServiceError(
            "SafeSky AI assistant is not yet activated in this environment. Live air and weather readings remain available.",
            status_code=503,
        )

    client = _get_groq_client(settings.groq_api_key.strip(), settings.groq_timeout_seconds)
    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    messages.extend(user_messages)

    model_name = settings.groq_model
    try:
        try:
            stream = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
        except NotFoundError as not_found_exc:
            logger.warning("Configured stream model '%s' unavailable (%s); trying fallback.", model_name, not_found_exc)
            fallback_model = await _pick_fallback_model(client, model_name)
            if not fallback_model:
                raise not_found_exc
            model_name = fallback_model
            stream = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta, model_name
    except AIServiceError:
        raise
    except Exception as exc:
        logger.error("AI stream request failed (%s): %s", model_name, exc)
        raise AIServiceError(
            "SafeSky AI is temporarily unable to answer right now. Please try again in a moment.",
            status_code=503,
        ) from exc
