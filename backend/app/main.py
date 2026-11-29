"""FastAPI application entry point for SafeSky."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import logging
import time
from typing import Deque, Dict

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


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    """Apply rate limiting and security headers to all requests.
    
    Rate Limiting:
    - Tracks requests per client IP in a sliding 60-second window
    - Limits to configured rate_limit_per_minute per IP
    - Automatically cleans up stale IP entries to bound memory
    - Enforces maximum tracked IPs to prevent memory exhaustion
    
    Security Headers:
    - X-Content-Type-Options: nosniff (prevent MIME sniffing)
    - X-Frame-Options: DENY (prevent clickjacking)
    - X-XSS-Protection: 1; mode=block (enable XSS filter)
    - Referrer-Policy: strict-origin-when-cross-origin
    - Permissions-Policy: restrict camera, microphone, geolocation
    - Strict-Transport-Security: HSTS for HTTPS (production only)
    - Content-Security-Policy: CSP policy (production only)
    """
    if request.url.path != "/api/health" and settings.app_env != "test":
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = _request_windows[client_ip]
        
        # Remove expired requests from window
        while window and now - window[0] > RATE_LIMITER_WINDOW_SECONDS:
            window.popleft()

        # Check rate limit
        if len(window) >= settings.rate_limit_per_minute:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded. Please wait a moment before sending more requests."},
            )

        window.append(now)

        # Bounded memory management
        if len(_request_windows) >= RATE_LIMITER_MAX_IPS:
            # Emergency cleanup: remove all stale entries
            cutoff_time = now - RATE_LIMITER_STALE_IP_TIMEOUT
            stale_ips = [
                ip for ip, dq in _request_windows.items()
                if not dq or (dq and dq[-1] < cutoff_time)
            ]
            for ip in stale_ips:
                _request_windows.pop(ip, None)
            
            # If still at capacity after cleanup, service temporarily unavailable
            if len(_request_windows) >= RATE_LIMITER_MAX_IPS:
                logger.warning("Rate limiter at maximum capacity (%d IPs), rejecting new clients", RATE_LIMITER_MAX_IPS)
                return JSONResponse(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    content={"detail": "Service temporarily at capacity. Please try again shortly."},
                )

        # Periodic cleanup at threshold
        if len(_request_windows) > RATE_LIMITER_CLEANUP_THRESHOLD:
            stale_ips = [
                ip for ip, dq in _request_windows.items()
                if not dq or now - dq[-1] > RATE_LIMITER_WINDOW_SECONDS
            ]
            for ip in stale_ips:
                _request_windows.pop(ip, None)

    response = await call_next(request)
    
    # Security headers for all responses
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-XSS-Protection", "1; mode=block")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self)")
    
    # Production-only strict security headers
    if settings.app_env == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains; preload")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https://air-quality-api.open-meteo.com https://api.open-meteo.com https://nominatim.openstreetmap.org https://api.groq.com;"
        )
    
    return response


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception):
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

