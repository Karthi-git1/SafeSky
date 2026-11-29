"""Centralized application configuration loaded from environment variables."""

import os
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, field_validator

_BASE_DIR = Path(__file__).resolve().parents[2]
_ENV_CANDIDATES = (
    _BASE_DIR / "backend" / ".env",
    _BASE_DIR / ".env",
    Path(__file__).resolve().parents[1] / ".env",
)


def _load_env_files(override: bool = False) -> None:
    """Load environment variables from candidate .env files if present."""
    for env_candidate in _ENV_CANDIDATES:
        if env_candidate.exists():
            load_dotenv(env_candidate, override=override)


_load_env_files(override=False)


class Settings(BaseModel):
    """Typed runtime configuration for SafeSky backend with validation."""
    
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    app_env: str = os.getenv("APP_ENV", "development")
    app_name: str = os.getenv("APP_NAME", "SafeSky API")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    allowed_origins_raw: str = os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    external_api_timeout_seconds: float = float(
        os.getenv("EXTERNAL_API_TIMEOUT_SECONDS", "25")
    )

    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    groq_timeout_seconds: float = float(os.getenv("GROQ_TIMEOUT_SECONDS", "30"))

    mongodb_uri: str = os.getenv("MONGODB_URI", "")
    mongodb_db_name: str = os.getenv("MONGODB_DB_NAME", "safesky")

    open_meteo_air_quality_url: str = os.getenv(
        "OPEN_METEO_AIR_QUALITY_URL",
        "https://air-quality-api.open-meteo.com/v1/air-quality",
    )
    open_meteo_weather_url: str = os.getenv(
        "OPEN_METEO_WEATHER_URL",
        "https://api.open-meteo.com/v1/forecast",
    )
    nominatim_base_url: str = os.getenv(
        "NOMINATIM_BASE_URL",
        "https://nominatim.openstreetmap.org",
    )
    nominatim_user_agent: str = os.getenv(
        "NOMINATIM_USER_AGENT",
        "SafeSky-UrbanAirQualityAssistant/1.0 (contact@safesky.local)",
    )

    @field_validator("rate_limit_per_minute")
    @classmethod
    def validate_rate_limit(cls, v: int) -> int:
        """Validate rate limit is within reasonable bounds.
        
        Args:
            v: Rate limit value to validate
            
        Returns:
            Validated rate limit value
            
        Raises:
            ValueError: If rate limit is outside valid range (1-10000)
        """
        if v < 1 or v > 10000:
            raise ValueError("RATE_LIMIT_PER_MINUTE must be between 1 and 10000")
        return v
    
    @field_validator("external_api_timeout_seconds")
    @classmethod
    def validate_external_api_timeout(cls, v: float) -> float:
        """Validate external API timeout is reasonable.
        
        Args:
            v: Timeout value to validate
            
        Returns:
            Validated timeout value
            
        Raises:
            ValueError: If timeout is outside valid range (1-120 seconds)
        """
        if v < 1.0 or v > 120.0:
            raise ValueError("EXTERNAL_API_TIMEOUT_SECONDS must be between 1 and 120")
        return v
    
    @field_validator("groq_timeout_seconds")
    @classmethod
    def validate_groq_timeout(cls, v: float) -> float:
        """Validate Groq API timeout is reasonable.
        
        Args:
            v: Timeout value to validate
            
        Returns:
            Validated timeout value
            
        Raises:
            ValueError: If timeout is outside valid range (1-180 seconds)
        """
        if v < 1.0 or v > 180.0:
            raise ValueError("GROQ_TIMEOUT_SECONDS must be between 1 and 180")
        return v
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is a valid Python logging level.
        
        Args:
            v: Log level string to validate
            
        Returns:
            Uppercased log level string
            
        Raises:
            ValueError: If log level is not valid
        """
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(valid_levels)}")
        return v_upper

    @property
    def allowed_origins(self) -> List[str]:
        """Parse allowed CORS origins from comma-separated string.
        
        Returns:
            List of allowed origin URLs
        """
        return [
            origin.strip().rstrip("/")
            for origin in self.allowed_origins_raw.split(",")
            if origin.strip()
        ]

    @property
    def has_valid_groq_key(self) -> bool:
        """Check if Groq API key is configured and not a placeholder.
        
        Returns:
            True if API key appears valid, False otherwise
        """
        key = self.groq_api_key.strip()
        return bool(key) and "your_groq_api_key" not in key.lower()

    @property
    def has_valid_mongodb_uri(self) -> bool:
        """Check if MongoDB URI is configured and not a placeholder.
        
        Returns:
            True if MongoDB URI appears valid, False otherwise
        """
        uri = self.mongodb_uri.strip()
        return (
            bool(uri)
            and "<username>" not in uri
            and "<password>" not in uri
            and "<cluster>" not in uri
        )


_cached_settings: Optional[Settings] = None
_cached_env_mtime: float = -1.0


def _current_env_mtime() -> float:
    """Return the latest modification timestamp across candidate .env files."""
    mtimes = [p.stat().st_mtime for p in _ENV_CANDIDATES if p.exists()]
    return max(mtimes) if mtimes else 0.0


def get_settings() -> Settings:
    """Return settings, automatically reloading if a .env file was edited."""
    global _cached_settings, _cached_env_mtime
    latest_mtime = _current_env_mtime()
    if _cached_settings is None or (
        latest_mtime > _cached_env_mtime and os.getenv("APP_ENV") != "test"
    ):
        if _cached_settings is not None:
            _load_env_files(override=True)
        _cached_settings = Settings(
            app_env=os.getenv("APP_ENV", "development"),
            app_name=os.getenv("APP_NAME", "SafeSky API"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            allowed_origins_raw=os.getenv(
                "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ),
            rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "60")),
            external_api_timeout_seconds=float(
                os.getenv("EXTERNAL_API_TIMEOUT_SECONDS", "25")
            ),
            groq_api_key=os.getenv("GROQ_API_KEY", ""),
            groq_model=os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
            groq_timeout_seconds=float(os.getenv("GROQ_TIMEOUT_SECONDS", "30")),
            mongodb_uri=os.getenv("MONGODB_URI", ""),
            mongodb_db_name=os.getenv("MONGODB_DB_NAME", "safesky"),
        )
        _cached_env_mtime = latest_mtime
    return _cached_settings
