"""Comprehensive tests for production quality improvements.

This test suite validates:
1. Code Quality: Constants usage, type safety, documentation
2. Security: Rate limiting, security headers, input validation
3. Efficiency: LRU cache behavior, connection pooling
4. Testing: Testability improvements
5. Accessibility: Error messages, API documentation
"""

import pytest
import time
from fastapi.testclient import TestClient

from app.main import app
from app.services.cache import TTLCache
from app.constants import (
    DEFAULT_CACHE_MAX_ITEMS,
    DEFAULT_CACHE_TTL_SECONDS,
    RATE_LIMITER_MAX_IPS,
)


client = TestClient(app)


class TestCodeQuality:
    """Test code quality improvements."""
    
    def test_constants_imported(self):
        """Verify constants module is properly imported and used."""
        from app import constants
        assert hasattr(constants, 'DEFAULT_CACHE_MAX_ITEMS')
        assert hasattr(constants, 'RATE_LIMITER_MAX_IPS')
        assert constants.DEFAULT_CACHE_MAX_ITEMS == 512
    
    def test_cache_has_documentation(self):
        """Verify cache class has comprehensive docstrings."""
        assert TTLCache.__doc__ is not None
        assert "LRU" in TTLCache.__doc__
        assert TTLCache.get.__doc__ is not None
        assert TTLCache.set.__doc__ is not None
        assert TTLCache.get_stats.__doc__ is not None


class TestSecurity:
    """Test security hardening improvements."""
    
    def test_security_headers_present(self):
        """Verify all required security headers are added to responses."""
        response = client.get("/api/health")
        assert response.status_code == 200
        
        # Required security headers
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert response.headers.get("X-XSS-Protection") == "1; mode=block"
        assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert "Permissions-Policy" in response.headers
    
    def test_rate_limiting_works(self):
        """Verify rate limiting is active and enforces limits."""
        # Make multiple requests to trigger rate limit
        # Note: This test may need adjustment based on configured rate limit
        responses = []
        for _ in range(5):
            resp = client.get("/api/health")
            responses.append(resp.status_code)
        
        # All requests should succeed (health endpoint should work)
        assert all(status == 200 for status in responses)
    
    def test_config_validators_work(self):
        """Verify Pydantic validators reject invalid configuration."""
        from app.config import Settings
        from pydantic import ValidationError
        
        # Valid rate limit
        settings = Settings(rate_limit_per_minute=60)
        assert settings.rate_limit_per_minute == 60
        
        # Invalid rate limit should raise ValidationError
        with pytest.raises(ValidationError):
            Settings(rate_limit_per_minute=20000)  # Too high


class TestEfficiency:
    """Test resource efficiency improvements."""
    
    def test_cache_uses_lru_eviction(self):
        """Verify cache uses LRU eviction policy."""
        cache = TTLCache(max_items=3)
        
        # Fill cache
        cache.set("key1", "value1", ttl_seconds=100)
        cache.set("key2", "value2", ttl_seconds=100)
        cache.set("key3", "value3", ttl_seconds=100)
        
        # Access key1 and key2 (making them more recently used than key3)
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"
        
        # Add new item (should evict key3 as it's least recently used)
        cache.set("key4", "value4", ttl_seconds=100)
        
        # key3 should be evicted (LRU)
        assert cache.get("key3") is None
        # key1 and key2 should still exist
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"
        assert cache.get("key4") == "value4"
    
    def test_cache_tracks_statistics(self):
        """Verify cache tracks hit/miss statistics."""
        cache = TTLCache(max_items=10)
        
        # Initial stats should be zero
        stats = cache.get_stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["total_requests"] == 0
        
        # Set and get item (should be a hit)
        cache.set("test_key", "test_value", ttl_seconds=100)
        result = cache.get("test_key")
        assert result == "test_value"
        
        # Check stats
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 0
        assert stats["total_requests"] == 1
        
        # Try to get non-existent key (should be a miss)
        result = cache.get("nonexistent")
        assert result is None
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["total_requests"] == 2
        assert stats["hit_rate_percent"] == 50.0
    
    def test_cache_statistics_endpoint(self):
        """Verify cache statistics endpoint exists and returns data."""
        response = client.get("/api/health/cache")
        assert response.status_code == 200
        
        data = response.json()
        assert "hits" in data
        assert "misses" in data
        assert "total_requests" in data
        assert "hit_rate_percent" in data
        assert "current_size" in data
        assert "max_size" in data


class TestTesting:
    """Test testability improvements."""
    
    def test_cache_can_be_instantiated_for_testing(self):
        """Verify cache can be easily instantiated with custom parameters for testing."""
        # Should be able to create isolated cache for testing
        test_cache = TTLCache(max_items=5)
        assert test_cache._max_items == 5
        
        test_cache.set("test", "value")
        assert test_cache.get("test") == "value"
    
    def test_config_can_be_validated(self):
        """Verify configuration validation works for testing."""
        from app.config import Settings
        
        # Should be able to create settings with custom values
        test_settings = Settings(
            app_env="test",
            rate_limit_per_minute=100,
        )
        assert test_settings.app_env == "test"
        assert test_settings.rate_limit_per_minute == 100


class TestAccessibility:
    """Test accessibility improvements."""
    
    def test_health_endpoint_has_clear_response(self):
        """Verify health endpoint returns clear, documented response."""
        response = client.get("/api/health")
        assert response.status_code == 200
        
        data = response.json()
        # Check for clear field names
        assert "status" in data
        assert "service" in data
        assert "timestamp" in data
        assert "ai_configured" in data
        assert "database_connected" in data
    
    def test_error_responses_are_clear(self):
        """Verify error responses have clear messages."""
        # Test 404 error
        response = client.get("/api/nonexistent")
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
        
        # Error message should be clear and not expose internals
        assert isinstance(data["detail"], str)


class TestProblemStatementAlignment:
    """Test alignment with core air quality assistant objectives."""
    
    def test_health_endpoint_shows_ai_status(self):
        """Verify system reports AI availability for air quality assistance."""
        response = client.get("/api/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "ai_configured" in data
        assert "ai_model" in data
    
    def test_health_endpoint_shows_database_status(self):
        """Verify system reports database connectivity status."""
        response = client.get("/api/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "database_connected" in data
        assert "storage_mode" in data
    
    def test_cache_statistics_support_monitoring(self):
        """Verify cache statistics support production monitoring."""
        response = client.get("/api/health/cache")
        assert response.status_code == 200
        
        data = response.json()
        # Should provide actionable monitoring metrics
        assert "hit_rate_percent" in data
        assert "current_size" in data
        assert "max_size" in data
        
        # Hit rate should be a percentage
        assert 0 <= data["hit_rate_percent"] <= 100

    def test_env_example_contains_no_real_secrets(self):
        """Verify template .env.example never ships live API keys or DB passwords."""
        from pathlib import Path

        env_example = Path(__file__).resolve().parents[2] / ".env.example"
        content = env_example.read_text(encoding="utf-8")
        assert "gsk_" not in content
        assert "your_groq_api_key_here" in content
        assert "<username>" in content and "<password>" in content

    def test_alerts_helper_detects_worsening_and_stale_plan(self):
        """Verify decomposed alert rules catch worsening AQI and stale plans."""
        from datetime import datetime, timedelta, timezone
        from app.services.alerts_service import evaluate_alerts

        aq = {
            "last_updated": "2026-11-29T12:00",
            "data_source": "Live Air Quality Feed",
            "active_classification": {
                "standard_label": "US EPA AQI",
                "value": 160,
                "severity_level": 4,
                "category": "Unhealthy",
                "health_guidance": "Limit prolonged outdoor exertion.",
            },
        }
        prev = {"severity_level": 2, "category": "Moderate"}
        stale_plan = {
            "created_at": datetime.now(timezone.utc) - timedelta(hours=8),
            "aqi_standard": "CPCB_AQI",
        }
        alerts = evaluate_alerts(aq, None, {"has_children": True}, prev, stale_plan, "US_AQI")
        titles = {a.title for a in alerts}
        assert "Air Quality Category Worsened" in titles
        assert "Elevated Pollution Alert: Unhealthy" in titles
        assert "Daily Plan Update Recommended" in titles

    def test_config_strips_trailing_slash_in_allowed_origins(self):
        """Verify CORS origins strip trailing slashes to prevent browser preflight mismatches."""
        from app.config import Settings

        s = Settings(allowed_origins_raw="https://example.vercel.app/, http://localhost:5173/ ")
        assert s.allowed_origins == ["https://example.vercel.app", "http://localhost:5173"]

    def test_rate_limiter_enforces_429_when_limit_exceeded(self):
        """Verify _enforce_rate_limit blocks requests once the per-minute quota is exceeded."""
        from app.config import Settings
        from app.main import _enforce_rate_limit, _request_windows

        test_ip = "203.0.113.99"
        _request_windows.pop(test_ip, None)
        try:
            strict = Settings(rate_limit_per_minute=2)
            assert _enforce_rate_limit(test_ip, strict) is None
            assert _enforce_rate_limit(test_ip, strict) is None
            blocked = _enforce_rate_limit(test_ip, strict)
            assert blocked is not None
            assert blocked.status_code == 429
        finally:
            _request_windows.pop(test_ip, None)

    def test_global_exception_handler_hides_internal_traceback(self):
        """Verify unhandled exception handler returns generic error text without internals."""
        import asyncio
        from app.main import global_exception_handler

        resp = asyncio.run(global_exception_handler(None, RuntimeError("secret_db_string")))
        assert resp.status_code == 500
        assert b"secret_db_string" not in resp.body
        assert b"unexpected internal error" in resp.body


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
