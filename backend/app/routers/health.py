"""Health and system status endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter

from app.config import get_settings
from app.database import db_manager
from app.services.cache import api_cache

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health")
async def health_check():
    """Main health check endpoint showing service status and configuration.
    
    Returns:
        Dictionary containing service health, configuration, and connectivity status
    """
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ai_configured": settings.has_valid_groq_key,
        "ai_model": settings.groq_model,
        "database_connected": db_manager.is_connected,
        "storage_mode": db_manager.storage_mode,
    }


@router.get("/health/cache")
async def cache_statistics():
    """Cache performance statistics for monitoring and optimization.
    
    Returns detailed metrics about cache effectiveness including hit/miss rates,
    current size, and overall performance. Useful for monitoring cache efficiency
    and identifying opportunities for optimization.
    
    Returns:
        Dictionary containing:
            - hits: Number of successful cache retrievals
            - misses: Number of cache misses
            - total_requests: Total cache lookups
            - hit_rate_percent: Cache hit percentage
            - current_size: Current number of cached items
            - max_size: Maximum cache capacity
    """
    return api_cache.get_stats()
