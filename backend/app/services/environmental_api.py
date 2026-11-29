"""External environmental API clients (Open-Meteo Air Quality, Weather, and Nominatim)."""

import asyncio
from datetime import datetime, timezone
import logging
import math
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings
from app.services.aqi_standards import AqiStandard, classify_aqi, compute_cpcb_aqi_from_pollutants
from app.services.cache import api_cache

logger = logging.getLogger("safesky.environmental_api")

WMO_WEATHER_CODES: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class ExternalAPIError(Exception):
    """Raised when an upstream environmental or geocoding API fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        """Initialize the error with a safe user-facing message and HTTP status code."""
        super().__init__(message)
        self.status_code = status_code


def _degrees_to_cardinal(degrees: Optional[float]) -> Optional[str]:
    """Convert compass wind direction in degrees to an 8-point cardinal label."""
    if degrees is None:
        return None
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = int((degrees + 22.5) // 45) % 8
    return dirs[idx]


def _round_coord(val: float) -> float:
    """Round coordinates to 3 decimal places (~110 m) for cache key sharing."""
    return round(float(val), 3)


_shared_http_client: Optional[httpx.AsyncClient] = None
_inflight_requests: Dict[str, asyncio.Future] = {}


def _get_http_client() -> httpx.AsyncClient:
    """Return a shared IPv4-preferred HTTPX client with keep-alive connection pooling."""
    global _shared_http_client
    if _shared_http_client is None or _shared_http_client.is_closed:
        settings = get_settings()
        timeout_sec = max(25.0, float(settings.external_api_timeout_seconds))
        transport = httpx.AsyncHTTPTransport(
            local_address="0.0.0.0",
            retries=1,
        )
        _shared_http_client = httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(timeout_sec, connect=10.0),
            limits=httpx.Limits(max_connections=40, max_keepalive_connections=20),
        )
    return _shared_http_client


async def close_http_client() -> None:
    """Close the shared HTTPX async client gracefully on shutdown."""
    global _shared_http_client
    if _shared_http_client is not None and not _shared_http_client.is_closed:
        await _shared_http_client.aclose()
        _shared_http_client = None


def _consume_future_exception(fut: asyncio.Future) -> None:
    """Retrieve unawaited future exceptions so asyncio does not log warnings."""
    if fut.done() and not fut.cancelled():
        try:
            fut.exception()
        except Exception:
            pass


def get_cached_environmental_snapshot(
    latitude: float,
    longitude: float,
    standard: AqiStandard = "US_AQI",
    hours: int = 24,
) -> Dict[str, Optional[Dict[str, Any]]]:
    """Return cached or stale-cached AQ, weather, and forecast without blocking on network."""
    lat_r, lon_r = _round_coord(latitude), _round_coord(longitude)
    aq_key = f"aq:{lat_r}:{lon_r}:{standard}"
    wx_key = f"wx:{lat_r}:{lon_r}"
    fc_key = f"aq_fc:{lat_r}:{lon_r}:{standard}:{hours}"
    return {
        "air_quality": api_cache.get(aq_key) or api_cache.get(f"stale:{aq_key}"),
        "weather": api_cache.get(wx_key) or api_cache.get(f"stale:{wx_key}"),
        "forecast": api_cache.get(fc_key) or api_cache.get(f"stale:{fc_key}"),
    }


async def _fetch_json_with_retry(
    url: str,
    params: Dict[str, Any],
    label: str,
    retries: int = 1,
    headers: Optional[Dict[str, str]] = None,
) -> Any:
    """Fetch JSON over the pooled IPv4 client with in-flight deduplication and retry."""
    inflight_key = f"{url}:{sorted(params.items())}"
    existing_future = _inflight_requests.get(inflight_key)
    if existing_future is not None and not existing_future.done():
        return await asyncio.shield(existing_future)

    loop = asyncio.get_running_loop()
    future: asyncio.Future = loop.create_future()
    future.add_done_callback(_consume_future_exception)
    _inflight_requests[inflight_key] = future

    try:
        last_exc: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                client = _get_http_client()
                resp = await client.get(url, params=params, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                if not future.done():
                    future.set_result(data)
                return data
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                status_code = exc.response.status_code if exc.response is not None else None
                logger.warning(
                    "%s attempt %d/%d failed (HTTP %s): %s",
                    label,
                    attempt + 1,
                    retries + 1,
                    status_code,
                    exc,
                )
                if status_code in (400, 403, 404, 429):
                    break
                if attempt < retries:
                    await asyncio.sleep(0.35 * (attempt + 1))
            except httpx.HTTPError as exc:
                last_exc = exc
                logger.warning(
                    "%s attempt %d/%d failed (%s): %s",
                    label,
                    attempt + 1,
                    retries + 1,
                    type(exc).__name__,
                    exc,
                )
                if attempt < retries:
                    await asyncio.sleep(0.35 * (attempt + 1))

        err = ExternalAPIError(f"Unable to fetch {label} right now.")
        if not future.done():
            future.set_exception(err)
        raise err from last_exc
    except Exception as exc:
        if not future.done():
            future.set_exception(exc)
        raise
    finally:
        _inflight_requests.pop(inflight_key, None)


def _parse_open_meteo_air_quality(
    payload: Dict[str, Any],
    latitude: float,
    longitude: float,
    standard: AqiStandard,
) -> Dict[str, Any]:
    """Normalize Open-Meteo current air quality payload with strict US/CPCB scale separation."""
    current = payload.get("current") or {}
    pm2_5 = current.get("pm2_5")
    pm10 = current.get("pm10")
    co = current.get("carbon_monoxide")
    no2 = current.get("nitrogen_dioxide")
    so2 = current.get("sulphur_dioxide")
    o3 = current.get("ozone")
    us_aqi = current.get("us_aqi")
    eu_aqi = current.get("european_aqi")

    us_class = classify_aqi("US_AQI", us_aqi=us_aqi)
    cpcb_class = classify_aqi(
        "CPCB_AQI",
        pm2_5=pm2_5,
        pm10=pm10,
        no2=no2,
        so2=so2,
        o3=o3,
        co_ug_m3=co,
    )
    active_class = cpcb_class if standard == "CPCB_AQI" else us_class
    now_iso = datetime.now(timezone.utc).isoformat()

    return {
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "timezone": payload.get("timezone", "UTC"),
        "last_updated": current.get("time") or now_iso,
        "fetched_at": now_iso,
        "data_source": "Live Air Quality Feed",
        "us_aqi": us_aqi,
        "european_aqi": eu_aqi,
        "cpcb_aqi": cpcb_class.value,
        "active_classification": active_class.__dict__,
        "us_classification": us_class.__dict__,
        "cpcb_classification": cpcb_class.__dict__,
        "pollutants": {
            "pm2_5": pm2_5,
            "pm10": pm10,
            "carbon_monoxide": co,
            "nitrogen_dioxide": no2,
            "sulphur_dioxide": so2,
            "ozone": o3,
        },
    }


async def fetch_air_quality(
    latitude: float,
    longitude: float,
    standard: AqiStandard = "US_AQI",
) -> Dict[str, Any]:
    """Fetch current air quality metrics from Open-Meteo Air Quality API."""
    lat_r, lon_r = _round_coord(latitude), _round_coord(longitude)
    cache_key = f"aq:{lat_r}:{lon_r}:{standard}"
    cached = api_cache.get(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": ",".join(
            [
                "us_aqi",
                "european_aqi",
                "pm10",
                "pm2_5",
                "carbon_monoxide",
                "nitrogen_dioxide",
                "sulphur_dioxide",
                "ozone",
            ]
        ),
        "timezone": "auto",
    }

    try:
        payload = await _fetch_json_with_retry(
            settings.open_meteo_air_quality_url, params, "live air quality data"
        )
    except ExternalAPIError:
        stale = api_cache.get(f"stale:{cache_key}")
        if stale is not None:
            return stale
        raise

    result = _parse_open_meteo_air_quality(payload, latitude, longitude, standard)
    api_cache.set(cache_key, result, ttl_seconds=600)
    api_cache.set(f"stale:{cache_key}", result, ttl_seconds=3600)
    return result


def _format_metno_symbol(symbol_code: Optional[str]) -> str:
    """Translate MET Norway weather symbol codes into concise readable descriptions."""
    if not symbol_code:
        return "Live conditions available"
    base = symbol_code.split("_")[0].lower()
    mapping = {
        "clearsky": "Clear sky",
        "fair": "Mainly clear",
        "partlycloudy": "Partly cloudy",
        "cloudy": "Overcast",
        "fog": "Fog",
        "lightrain": "Light rain",
        "rain": "Rain",
        "heavyrain": "Heavy rain",
        "lightrainshowers": "Light rain showers",
        "rainshowers": "Rain showers",
        "heavyrainshowers": "Heavy rain showers",
        "lightsleet": "Light sleet",
        "sleet": "Sleet",
        "lightsnow": "Light snow",
        "snow": "Snow",
        "heavysnow": "Heavy snow",
        "rainandthunder": "Thunderstorm",
        "lightrainandthunder": "Light rain with thunder",
        "heavyrainandthunder": "Heavy rain with thunder",
    }
    return mapping.get(base, base.replace("and", " & ").title())


def _compute_apparent_temp_c(
    temp_c: Optional[float], humidity_pct: Optional[float], wind_ms: Optional[float]
) -> Optional[float]:
    """Compute Steadman Apparent Temperature from real temperature, humidity, and wind."""
    if temp_c is None or humidity_pct is None or wind_ms is None:
        return temp_c
    vapor_pressure = (humidity_pct / 100.0) * 6.105 * math.exp(
        (17.27 * temp_c) / (237.7 + temp_c)
    )
    apparent = temp_c + 0.33 * vapor_pressure - 0.70 * wind_ms - 4.00
    return round(apparent, 1)


async def _fetch_weather_from_met_no(
    latitude: float, longitude: float, user_agent: str
) -> Dict[str, Any]:
    """Secondary no-key weather fallback using MET Norway Locationforecast 2.0."""
    payload = await _fetch_json_with_retry(
        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
        {"lat": round(float(latitude), 4), "lon": round(float(longitude), 4)},
        "backup live weather data",
        retries=0,
        headers={"User-Agent": user_agent},
    )
    timeseries = ((payload.get("properties") or {}).get("timeseries")) or []
    if not timeseries:
        raise ExternalAPIError("Backup weather service returned no timeseries.")

    first = timeseries[0]
    data = first.get("data") or {}
    instant = (data.get("instant") or {}).get("details") or {}
    next_1h = ((data.get("next_1_hours") or {}).get("summary") or {}).get("symbol_code")
    next_6h = ((data.get("next_6_hours") or {}).get("summary") or {}).get("symbol_code")
    symbol = next_1h or next_6h

    temp_c = instant.get("air_temperature")
    humidity = instant.get("relative_humidity")
    wind_ms = instant.get("wind_speed")
    wind_kmh = round(float(wind_ms) * 3.6, 1) if wind_ms is not None else None
    wind_dir = instant.get("wind_from_direction")
    now_iso = datetime.now(timezone.utc).isoformat()

    return {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "UTC",
        "last_updated": first.get("time") or now_iso,
        "fetched_at": now_iso,
        "data_source": "Live Weather Feed",
        "temperature_c": temp_c,
        "apparent_temperature_c": _compute_apparent_temp_c(temp_c, humidity, wind_ms),
        "humidity_percent": humidity,
        "wind_speed_kmh": wind_kmh,
        "wind_direction_deg": wind_dir,
        "wind_direction_cardinal": _degrees_to_cardinal(wind_dir),
        "weather_code": None,
        "weather_condition": _format_metno_symbol(symbol),
    }


def _parse_open_meteo_weather(
    payload: Dict[str, Any], latitude: float, longitude: float
) -> Dict[str, Any]:
    """Normalize Open-Meteo current weather payload into WeatherResponse fields."""
    current = payload.get("current") or {}
    code = current.get("weather_code")
    wind_dir = current.get("wind_direction_10m")
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "timezone": payload.get("timezone", "UTC"),
        "last_updated": current.get("time") or now_iso,
        "fetched_at": now_iso,
        "data_source": "Live Weather Feed",
        "temperature_c": current.get("temperature_2m"),
        "apparent_temperature_c": current.get("apparent_temperature"),
        "humidity_percent": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "wind_direction_deg": wind_dir,
        "wind_direction_cardinal": _degrees_to_cardinal(wind_dir),
        "weather_code": code,
        "weather_condition": WMO_WEATHER_CODES.get(code, "Conditions available"),
    }


async def fetch_weather(latitude: float, longitude: float) -> Dict[str, Any]:
    """Fetch current weather conditions with automatic backup provider fallback."""
    lat_r, lon_r = _round_coord(latitude), _round_coord(longitude)
    cache_key = f"wx:{lat_r}:{lon_r}"
    cached = api_cache.get(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,wind_direction_10m",
        "timezone": "auto",
    }

    result: Optional[Dict[str, Any]] = None
    try:
        payload = await _fetch_json_with_retry(
            settings.open_meteo_weather_url, params, "live weather data", retries=0
        )
        result = _parse_open_meteo_weather(payload, latitude, longitude)
    except ExternalAPIError as primary_err:
        logger.warning("Primary weather provider unavailable (%s); trying backup feed.", primary_err)
        try:
            result = await _fetch_weather_from_met_no(
                latitude, longitude, settings.nominatim_user_agent
            )
        except ExternalAPIError:
            stale = api_cache.get(f"stale:{cache_key}")
            if stale is not None:
                return stale
            raise primary_err

    api_cache.set(cache_key, result, ttl_seconds=600)
    api_cache.set(f"stale:{cache_key}", result, ttl_seconds=3600)
    return result


def _find_forecast_start_index(times: List[str], hours: int) -> int:
    """Locate the current UTC hour slot inside a forecast array safely."""
    start_idx = 0
    now_hour_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
    for idx, t in enumerate(times):
        if t.startswith(now_hour_prefix):
            start_idx = idx
            break
    if start_idx + hours > len(times):
        return 0
    return start_idx


def _safe_series_val(series: Optional[List[Any]], index: int) -> Any:
    """Safely index an hourly forecast series even if truncated."""
    if not series or index >= len(series):
        return None
    return series[index]


def _build_hourly_forecast_points(
    aq_h: Dict[str, Any],
    wx_h: Dict[str, Any],
    times: List[str],
    standard: AqiStandard,
    start_idx: int,
    end_idx: int,
) -> List[Dict[str, Any]]:
    """Build aligned hourly forecast records for charts and planners."""
    points: List[Dict[str, Any]] = []
    for i in range(start_idx, end_idx):
        pm2_5 = _safe_series_val(aq_h.get("pm2_5"), i)
        pm10 = _safe_series_val(aq_h.get("pm10"), i)
        co = _safe_series_val(aq_h.get("carbon_monoxide"), i)
        no2 = _safe_series_val(aq_h.get("nitrogen_dioxide"), i)
        so2 = _safe_series_val(aq_h.get("sulphur_dioxide"), i)
        o3 = _safe_series_val(aq_h.get("ozone"), i)
        us_aqi = _safe_series_val(aq_h.get("us_aqi"), i)
        eu_aqi = _safe_series_val(aq_h.get("european_aqi"), i)

        cpcb_val, _ = compute_cpcb_aqi_from_pollutants(
            pm2_5=pm2_5, pm10=pm10, no2=no2, so2=so2, o3=o3, co_ug_m3=co
        )
        cls = classify_aqi(
            standard,
            us_aqi=us_aqi,
            pm2_5=pm2_5,
            pm10=pm10,
            no2=no2,
            so2=so2,
            o3=o3,
            co_ug_m3=co,
        )
        points.append(
            {
                "time": times[i],
                "us_aqi": us_aqi,
                "european_aqi": eu_aqi,
                "cpcb_aqi": cpcb_val,
                "active_aqi": cls.value,
                "active_category": cls.category,
                "pm2_5": pm2_5,
                "pm10": pm10,
                "ozone": o3,
                "nitrogen_dioxide": no2,
                "temperature_c": _safe_series_val(wx_h.get("temperature_2m"), i),
                "humidity_percent": _safe_series_val(wx_h.get("relative_humidity_2m"), i),
                "wind_speed_kmh": _safe_series_val(wx_h.get("wind_speed_10m"), i),
            }
        )
    return points


async def fetch_air_quality_forecast(
    latitude: float,
    longitude: float,
    standard: AqiStandard = "US_AQI",
    hours: int = 24,
) -> Dict[str, Any]:
    """Fetch hourly air quality and weather forecast for trend charts and planning."""
    lat_r, lon_r = _round_coord(latitude), _round_coord(longitude)
    cache_key = f"aq_fc:{lat_r}:{lon_r}:{standard}:{hours}"
    cached = api_cache.get(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    aq_params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "us_aqi,european_aqi,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "forecast_days": 2,
        "timezone": "auto",
    }
    wx_params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "forecast_days": 2,
        "timezone": "auto",
    }

    aq_res, wx_res = await asyncio.gather(
        _fetch_json_with_retry(
            settings.open_meteo_air_quality_url, aq_params, "hourly air quality forecast"
        ),
        _fetch_json_with_retry(
            settings.open_meteo_weather_url, wx_params, "hourly weather forecast", retries=0
        ),
        return_exceptions=True,
    )

    if isinstance(aq_res, Exception):
        stale = api_cache.get(f"stale:{cache_key}")
        if stale is not None:
            return stale
        raise ExternalAPIError("Unable to fetch hourly air quality forecast right now.") from aq_res

    aq_payload = aq_res
    wx_payload = wx_res if not isinstance(wx_res, Exception) else {}
    aq_h = aq_payload.get("hourly") or {}
    wx_h = wx_payload.get("hourly") or {}
    times = aq_h.get("time") or []

    start_idx = _find_forecast_start_index(times, hours)
    end_idx = min(len(times), start_idx + hours)
    points = _build_hourly_forecast_points(aq_h, wx_h, times, standard, start_idx, end_idx)

    result = {
        "latitude": aq_payload.get("latitude", latitude),
        "longitude": aq_payload.get("longitude", longitude),
        "standard": standard,
        "timezone": aq_payload.get("timezone", "UTC"),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "data_source": "Open-Meteo Air Quality & Weather APIs",
        "hourly": points,
    }
    api_cache.set(cache_key, result, ttl_seconds=600)
    api_cache.set(f"stale:{cache_key}", result, ttl_seconds=3600)
    return result


async def _search_nominatim(client: httpx.AsyncClient, query: str, limit: int) -> List[Dict[str, Any]]:
    settings = get_settings()
    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": limit,
        "dedupe": 1,
    }
    headers = {"User-Agent": settings.nominatim_user_agent}
    resp = await client.get(f"{settings.nominatim_base_url}/search", params=params, headers=headers)
    resp.raise_for_status()
    items = resp.json() or []
    results: List[Dict[str, Any]] = []
    for item in items:
        addr = item.get("address") or {}
        locality = (
            addr.get("village")
            or addr.get("hamlet")
            or addr.get("town")
            or addr.get("suburb")
            or addr.get("neighbourhood")
            or addr.get("city")
            or addr.get("county")
        )
        name = item.get("name") or locality or item.get("display_name", "").split(",")[0]
        results.append(
            {
                "name": name,
                "display_name": item.get("display_name", name),
                "latitude": float(item["lat"]),
                "longitude": float(item["lon"]),
                "country": addr.get("country"),
                "state": addr.get("state"),
                "city": locality,
            }
        )
    return results


async def _search_open_meteo_geocoding(client: httpx.AsyncClient, query: str, limit: int) -> List[Dict[str, Any]]:
    """Query Open-Meteo GeoNames index, which has strong coverage of villages and hamlets."""
    resp = await client.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": query, "count": limit, "language": "en", "format": "json"},
    )
    resp.raise_for_status()
    data = resp.json() or {}
    results: List[Dict[str, Any]] = []
    for item in data.get("results") or []:
        parts = [
            item.get("name"),
            item.get("admin3"),
            item.get("admin2"),
            item.get("admin1"),
            item.get("country"),
        ]
        display = ", ".join([p for p in parts if p])
        results.append(
            {
                "name": item.get("name") or display,
                "display_name": display,
                "latitude": float(item["latitude"]),
                "longitude": float(item["longitude"]),
                "country": item.get("country"),
                "state": item.get("admin1"),
                "city": item.get("admin2") or item.get("name"),
            }
        )
    return results


async def search_locations(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Search cities, towns, villages, and hamlets across Open-Meteo Geocoding & Nominatim."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        return []

    cache_key = f"loc_search_v3:{cleaned.lower()}:{limit}"
    cached = api_cache.get(cache_key)
    if cached is not None:
        return cached

    client = _get_http_client()
    batches = await asyncio.gather(
        _search_open_meteo_geocoding(client, cleaned, limit),
        _search_nominatim(client, cleaned, limit),
        return_exceptions=True,
    )

    merged: List[Dict[str, Any]] = []
    had_success = False
    for batch in batches:
        if isinstance(batch, Exception):
            logger.warning("Geocoding provider failed during search: %s", batch)
            continue
        had_success = True
        for loc in batch:
            # Deduplicate places within ~2 km with similar names
            is_dup = any(
                abs(existing["latitude"] - loc["latitude"]) < 0.02
                and abs(existing["longitude"] - loc["longitude"]) < 0.02
                and existing["name"].lower() == loc["name"].lower()
                for existing in merged
            )
            if not is_dup:
                merged.append(loc)

    if not had_success:
        raise ExternalAPIError(
            "Unable to search locations right now. Please try again in a moment."
        )

    final_results = merged[:limit]
    api_cache.set(cache_key, final_results, ttl_seconds=3600)
    return final_results


async def reverse_geocode(latitude: float, longitude: float) -> Dict[str, Any]:
    """Reverse geocode coordinates to a human-readable village, town, or city."""
    lat_r, lon_r = _round_coord(latitude), _round_coord(longitude)
    cache_key = f"nom_rev:{lat_r}:{lon_r}"
    cached = api_cache.get(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    params = {
        "lat": latitude,
        "lon": longitude,
        "format": "jsonv2",
        "addressdetails": 1,
        "zoom": 14,
    }
    headers = {"User-Agent": settings.nominatim_user_agent}

    try:
        client = _get_http_client()
        resp = await client.get(
            f"{settings.nominatim_base_url}/reverse", params=params, headers=headers
        )
        resp.raise_for_status()
        item = resp.json()
    except httpx.HTTPError as exc:
        logger.warning("Reverse geocode failed: %s", exc)
        return {
            "name": f"{latitude:.3f}, {longitude:.3f}",
            "display_name": f"Selected Map Point ({latitude:.4f}, {longitude:.4f})",
            "latitude": latitude,
            "longitude": longitude,
            "country": None,
            "state": None,
            "city": None,
        }

    addr = item.get("address") or {}
    city = (
        addr.get("village")
        or addr.get("hamlet")
        or addr.get("town")
        or addr.get("suburb")
        or addr.get("neighbourhood")
        or addr.get("city")
        or addr.get("county")
    )
    name = city or item.get("name") or f"{latitude:.3f}, {longitude:.3f}"
    result = {
        "name": name,
        "display_name": item.get("display_name") or name,
        "latitude": latitude,
        "longitude": longitude,
        "country": addr.get("country"),
        "state": addr.get("state"),
        "city": city,
    }
    api_cache.set(cache_key, result, ttl_seconds=3600)
    return result

