"""Centralized configuration constants for SafeSky application.

This module contains all magic numbers and configuration values used throughout
the application, making them easily discoverable and modifiable.
"""

# Cache Configuration
DEFAULT_CACHE_MAX_ITEMS = 512
"""Maximum number of items to store in TTL cache before eviction."""

DEFAULT_CACHE_TTL_SECONDS = 300
"""Default time-to-live for cache entries in seconds (5 minutes)."""

AIR_QUALITY_CACHE_TTL = 600
"""Cache TTL for air quality data in seconds (10 minutes)."""

WEATHER_CACHE_TTL = 600
"""Cache TTL for weather data in seconds (10 minutes)."""

LOCATION_SEARCH_CACHE_TTL = 3600
"""Cache TTL for location search results in seconds (1 hour)."""

STALE_CACHE_TTL_SECONDS = 3600
"""TTL for stale cache fallback in seconds (1 hour)."""

# Rate Limiting
DEFAULT_RATE_LIMIT_PER_MINUTE = 60
"""Default number of requests allowed per IP per minute."""

RATE_LIMITER_MAX_IPS = 10000
"""Maximum number of unique IP addresses to track in rate limiter."""

RATE_LIMITER_CLEANUP_THRESHOLD = 1000
"""Threshold at which rate limiter performs cleanup of stale IPs."""

RATE_LIMITER_WINDOW_SECONDS = 60
"""Time window for rate limiting in seconds."""

RATE_LIMITER_STALE_IP_TIMEOUT = 60
"""Seconds of inactivity before an IP is considered stale."""

# External API Timeouts
DEFAULT_EXTERNAL_API_TIMEOUT = 25.0
"""Default timeout for external API requests in seconds."""

DEFAULT_GROQ_TIMEOUT = 30.0
"""Default timeout for Groq AI requests in seconds."""

CONNECT_TIMEOUT = 10.0
"""Connection timeout for HTTP requests in seconds."""

# HTTP Connection Pooling
MAX_HTTP_CONNECTIONS = 40
"""Maximum number of concurrent HTTP connections."""

MAX_KEEPALIVE_CONNECTIONS = 20
"""Maximum number of persistent keepalive connections."""

GROQ_MAX_CONNECTIONS = 20
"""Maximum concurrent connections for Groq client."""

GROQ_MAX_KEEPALIVE = 10
"""Maximum keepalive connections for Groq client."""

# Database TTL Policies (in days)
CONVERSATIONS_TTL_DAYS = 30
"""Days before inactive conversations are automatically deleted."""

SAVED_PLANS_TTL_DAYS = 30
"""Days before saved plans are automatically deleted."""

POLLUTION_HISTORY_TTL_DAYS = 60
"""Days before pollution history records are automatically deleted."""

# In-Memory Fallback Limits
MAX_MEMORY_CONVERSATIONS = 100
"""Maximum conversations to keep in memory fallback."""

MAX_MEMORY_SAVED_PLANS = 100
"""Maximum saved plans to keep in memory fallback."""

MAX_MEMORY_POLLUTION_HISTORY = 200
"""Maximum pollution history records to keep in memory fallback."""

MAX_MEMORY_USER_ACTIVITIES = 200
"""Maximum user activity records to keep in memory fallback."""

CONVERSATION_MAX_MESSAGES = 40
"""Maximum messages to retain per conversation."""

# Request Size Limits
MAX_REQUEST_BODY_SIZE = 1_048_576
"""Maximum HTTP request body size in bytes (1 MB)."""

# AI Configuration
AI_CHAT_HISTORY_WINDOW = 4
"""Number of previous messages to include in chat context."""

AI_CHAT_MAX_MESSAGE_LENGTH = 1500
"""Maximum length of user chat messages."""

AI_CHAT_TEMPERATURE = 0.3
"""Temperature setting for AI chat completions."""

AI_CHAT_MAX_TOKENS = 380
"""Maximum tokens for AI chat responses."""

AI_RECOMMENDATIONS_MAX_TOKENS = 900
"""Maximum tokens for AI recommendations."""

# Geocoding
GEOCODING_MIN_QUERY_LENGTH = 2
"""Minimum characters required for location search."""

GEOCODING_DEFAULT_LIMIT = 10
"""Default number of results to return from location search."""

GEOCODING_DEDUP_THRESHOLD_DEGREES = 0.02
"""Distance threshold in degrees for deduplicating locations (~2 km)."""

REVERSE_GEOCODE_ZOOM = 14
"""Zoom level for reverse geocoding requests."""

# Forecast Configuration
DEFAULT_FORECAST_HOURS = 24
"""Default number of hours to include in forecast."""

FORECAST_DAYS = 2
"""Number of days to fetch from forecast API."""

# Coordinate Rounding
COORDINATE_PRECISION = 3
"""Decimal places for rounding coordinates."""

# Duplicate Detection
POLLUTION_READING_DEDUP_SECONDS = 300
"""Seconds within which duplicate pollution readings are ignored (5 minutes)."""

# MongoDB Configuration
MONGODB_SERVER_SELECTION_TIMEOUT_MS = 5000
"""MongoDB server selection timeout in milliseconds."""

MONGODB_CONNECT_TIMEOUT_MS = 5000
"""MongoDB connection timeout in milliseconds."""

MONGODB_SOCKET_TIMEOUT_MS = 10000
"""MongoDB socket timeout in milliseconds."""
