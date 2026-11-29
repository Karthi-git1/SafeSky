"""FastAPI application entry point for SafeSky."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import logging
import time
from typing import Deque, Dict, Optional

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.constants import (
    RATE_LIMITER_CLEANUP_THRESHOLD,
    RATE_LIMITER_MAX_IPS,
    RATE_LIMITER_STALE_IP_TIMEOUT,
    RATE_LIMITER_WINDOW_SECONDS,
)
from app.database import db_manager
from app.services.environmental_api import close_http_client
from app.services.groq_service import close_groq_client
from app.routers import (
    assistant,
    environmental,
    health,
    impact,
    indoor,
    planner,
    profile,
    sustainable,
)

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("safesky.app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage database, HTTP, and AI client startup and graceful shutdown."""
    logger.info("Starting SafeSky API (%s)...", settings.app_env)
    db_manager.connect()
    yield
    await close_http_client()
    await close_groq_client()
    db_manager.close()
    logger.info("SafeSky API stopped.")


app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Urban Air Quality Assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Simple sliding-window in-memory rate limiter per client IP
_request_windows: Dict[str, Deque[float]] = defaultdict(deque)


def _enforce_rate_limit(client_ip: str, runtime_settings) -> Optional[JSONResponse]:
    """Enforce per-IP sliding-window rate limits with bounded memory cleanup."""
    now = time.monotonic()
    window = _request_windows[client_ip]
    while window and now - window[0] > RATE_LIMITER_WINDOW_SECONDS:
        window.popleft()

    if len(window) >= runtime_settings.rate_limit_per_minute:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please wait a moment before sending more requests."},
        )

    window.append(now)
    if len(_request_windows) >= RATE_LIMITER_MAX_IPS:
        cutoff_time = now - RATE_LIMITER_STALE_IP_TIMEOUT
        stale_ips = [ip for ip, dq in _request_windows.items() if not dq or dq[-1] < cutoff_time]
        for ip in stale_ips:
            _request_windows.pop(ip, None)
        if len(_request_windows) >= RATE_LIMITER_MAX_IPS:
            logger.warning("Rate limiter at maximum capacity (%d IPs), rejecting new clients", RATE_LIMITER_MAX_IPS)
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": "Service temporarily at capacity. Please try again shortly."},
            )
    elif len(_request_windows) > RATE_LIMITER_CLEANUP_THRESHOLD:
        stale_ips = [ip for ip, dq in _request_windows.items() if not dq or now - dq[-1] > RATE_LIMITER_WINDOW_SECONDS]
        for ip in stale_ips:
            _request_windows.pop(ip, None)
    return None


def _apply_security_headers(response, runtime_settings) -> None:
    """Attach standard HTTP security headers and production CSP/HSTS directives."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-XSS-Protection", "1; mode=block")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self)")
    if runtime_settings.app_env == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains; preload")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https://air-quality-api.open-meteo.com https://api.open-meteo.com https://api.met.no https://nominatim.openstreetmap.org https://api.groq.com;",
        )


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    """Apply sliding-window rate limiting and standard security response headers."""
    runtime_settings = get_settings()
    if request.url.path != "/api/health" and runtime_settings.app_env != "test":
        client_ip = request.client.host if request.client else "unknown"
        blocked = _enforce_rate_limit(client_ip, runtime_settings)
        if blocked is not None:
            _apply_security_headers(blocked, runtime_settings)
            return blocked

    response = await call_next(request)
    _apply_security_headers(response, runtime_settings)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception):
    """Return safe generic error responses without exposing stack traces."""
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


app.include_router(health.router)
app.include_router(environmental.router)
app.include_router(assistant.router)
app.include_router(planner.router)
app.include_router(indoor.router)
app.include_router(sustainable.router)
app.include_router(impact.router)
app.include_router(profile.router)

