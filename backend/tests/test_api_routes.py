"""Integration tests for FastAPI routes, validation, mocking external APIs & failures."""

from unittest.mock import AsyncMock, patch


SAMPLE_AQ = {
    "latitude": 28.6139,
    "longitude": 77.209,
    "timezone": "Asia/Kolkata",
    "last_updated": "2026-11-28T15:00",
    "fetched_at": "2026-11-28T10:00:00Z",
    "data_source": "Open-Meteo Air Quality API",
    "us_aqi": 165,
    "european_aqi": 92,
    "cpcb_aqi": 210,
    "active_classification": {
        "standard": "US_AQI",
        "standard_label": "US EPA AQI",
        "value": 165,
        "category": "Unhealthy",
        "severity_level": 4,
        "health_guidance": "Everyone may begin to experience health effects.",
        "dominant_pollutant": None,
        "note": None,
    },
    "us_classification": {
        "standard": "US_AQI",
        "standard_label": "US EPA AQI",
        "value": 165,
        "category": "Unhealthy",
        "severity_level": 4,
        "health_guidance": "Everyone may begin to experience health effects.",
        "dominant_pollutant": None,
        "note": None,
    },
    "cpcb_classification": {
        "standard": "CPCB_AQI",
        "standard_label": "Indian CPCB AQI",
        "value": 210,
        "category": "Poor",
        "severity_level": 4,
        "health_guidance": "May cause breathing discomfort.",
        "dominant_pollutant": "PM2.5",
        "note": None,
    },
    "pollutants": {
        "pm2_5": 92.5,
        "pm10": 140.0,
        "carbon_monoxide": 900.0,
        "nitrogen_dioxide": 48.0,
        "sulphur_dioxide": 14.0,
        "ozone": 62.0,
    },
}

SAMPLE_WEATHER = {
    "latitude": 28.6139,
    "longitude": 77.209,
    "timezone": "Asia/Kolkata",
    "last_updated": "2026-11-28T15:00",
    "fetched_at": "2026-11-28T10:00:00Z",
    "data_source": "Open-Meteo Weather API",
    "temperature_c": 24.5,
    "apparent_temperature_c": 24.0,
    "humidity_percent": 52,
    "wind_speed_kmh": 7.5,
    "wind_direction_deg": 290,
    "wind_direction_cardinal": "W",
    "weather_code": 1,
    "weather_condition": "Mainly clear",
}


def test_health_endpoint_and_security_headers(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    body = resp.json()
    assert body["status"] == "ok"
    assert body["ai_configured"] is False
    assert body["storage_mode"] == "in_memory_fallback"


def test_invalid_session_id_rejected(client):
    resp = client.get("/api/environment/overview?latitude=12.97&longitude=77.59&session_id=bad$sess!")
    assert resp.status_code == 422


def test_overview_bundle_and_alerts_workflow(client):
    sample_forecast = {
        "latitude": 28.6139,
        "longitude": 77.209,
        "standard": "US_AQI",
        "timezone": "Asia/Kolkata",
        "fetched_at": "2026-11-28T10:00:00Z",
        "data_source": "Open-Meteo Air Quality & Weather APIs",
        "hourly": [
            {"time": "2026-11-28T15:00", "us_aqi": 165, "active_aqi": 165, "pm2_5": 92.5, "pm10": 140.0, "ozone": 62.0, "nitrogen_dioxide": 48.0},
            {"time": "2026-11-28T16:00", "us_aqi": 215, "active_aqi": 215, "pm2_5": 135.0, "pm10": 180.0, "ozone": 70.0, "nitrogen_dioxide": 55.0},
        ],
    }
    with patch("app.routers.environmental.fetch_air_quality", new=AsyncMock(return_value=SAMPLE_AQ)), patch(
        "app.routers.environmental.fetch_weather", new=AsyncMock(return_value=SAMPLE_WEATHER)
    ), patch("app.routers.environmental.fetch_air_quality_forecast", new=AsyncMock(return_value=sample_forecast)):
        ov = client.get(
            "/api/environment/overview?latitude=28.6139&longitude=77.209&standard=US_AQI&session_id=ov_sess_1&location_name=Delhi"
        )
        assert ov.status_code == 200
        body = ov.json()
        assert body["air_quality"]["us_aqi"] == 165
        assert body["weather"]["temperature_c"] == 24.5
        assert len(body["forecast"]["hourly"]) == 2
        assert any("Elevated Pollution Alert" in a["title"] or "Forecasted" in a["title"] for a in body["alerts"])


def test_invalid_coordinates_rejected(client):
    resp = client.get("/api/air-quality?latitude=140&longitude=77")
    assert resp.status_code == 422


def test_air_quality_and_weather_routes_with_mocked_upstream(client):
    with patch("app.routers.environmental.fetch_air_quality", new=AsyncMock(return_value=SAMPLE_AQ)), patch(
        "app.routers.environmental.fetch_weather", new=AsyncMock(return_value=SAMPLE_WEATHER)
    ):
        aq_resp = client.get("/api/air-quality?latitude=28.6139&longitude=77.209&session_id=test_sess_1")
        assert aq_resp.status_code == 200
        assert aq_resp.json()["us_aqi"] == 165

        wx_resp = client.get("/api/weather?latitude=28.6139&longitude=77.209")
        assert wx_resp.status_code == 200
        assert wx_resp.json()["weather_condition"] == "Mainly clear"


def test_profile_impact_and_history_workflow(client):
    profile_resp = client.post(
        "/api/profile",
        json={
            "session_id": "test_sess_2",
            "display_name": "Aarav",
            "city": "Bengaluru",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "aqi_standard": "CPCB_AQI",
            "family_size": 4,
            "has_children": True,
            "has_elderly": False,
            "has_air_purifier": True,
        },
    )
    assert profile_resp.status_code == 200
    assert profile_resp.json()["profile"]["display_name"] == "Aarav"

    get_prof = client.get("/api/profile?session_id=test_sess_2")
    assert get_prof.status_code == 200
    assert get_prof.json()["found"] is True

    impact_resp = client.post(
        "/api/impact/calculate",
        json={
            "session_id": "test_sess_2",
            "distance_km": 15,
            "vehicle_type": "car_small",
            "fuel_type": "petrol",
            "passengers": 1,
            "alternative_mode": "metro_rail",
            "trips_per_week": 5,
            "save_activity": True,
        },
    )
    assert impact_resp.status_code == 200
    assert impact_resp.json()["saved_to_history"] is True
    assert impact_resp.json()["avoided_emissions_kg"]["daily"] > 0

    history_resp = client.get("/api/history?session_id=test_sess_2")
    assert history_resp.status_code == 200
    assert len(history_resp.json()["user_activities"]) == 1


def test_weather_falls_back_to_met_no_when_primary_fails(client):
    from app.services.environmental_api import ExternalAPIError

    sample_met_no = {
        "properties": {
            "timeseries": [
                {
                    "time": "2026-11-29T11:00:00Z",
                    "data": {
                        "instant": {
                            "details": {
                                "air_temperature": 27.2,
                                "relative_humidity": 80.0,
                                "wind_from_direction": 180.0,
                                "wind_speed": 3.0,
                            }
                        },
                        "next_1_hours": {"summary": {"symbol_code": "partlycloudy_day"}},
                    },
                }
            ]
        }
    }

    async def fake_fetch_json(url, params, label, retries=1, headers=None):
        if "open-meteo" in url:
            raise ExternalAPIError("Unable to fetch live weather data right now.")
        return sample_met_no

    with patch("app.services.environmental_api._fetch_json_with_retry", side_effect=fake_fetch_json):
        resp = client.get("/api/weather?latitude=8.9287&longitude=77.3881")
        assert resp.status_code == 200
        body = resp.json()
        assert body["temperature_c"] == 27.2
        assert body["humidity_percent"] == 80.0
        assert body["wind_speed_kmh"] == 10.8
        assert body["wind_direction_cardinal"] == "S"
        assert body["weather_condition"] == "Partly cloudy"
        assert body["apparent_temperature_c"] is not None


def test_location_search_and_reverse_fallback(client):
    om_hits = [{"name": "Tenkasi", "display_name": "Tenkasi, Tamil Nadu, India", "latitude": 8.96, "longitude": 77.31, "country": "India", "state": "Tamil Nadu", "city": "Tenkasi"}]
    nom_hits = [{"name": "Tenkasi", "display_name": "Tenkasi, India", "latitude": 8.961, "longitude": 77.311, "country": "India", "state": "Tamil Nadu", "city": "Tenkasi"}]

    with patch("app.services.environmental_api._search_open_meteo_geocoding", new=AsyncMock(return_value=om_hits)), patch(
        "app.services.environmental_api._search_nominatim", new=AsyncMock(return_value=nom_hits)
    ):
        resp = client.get("/api/locations/search?q=Tenkasi")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 1
        assert items[0]["name"] == "Tenkasi"

    import httpx
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=httpx.ConnectError("offline"))
    with patch("app.services.environmental_api._get_http_client", return_value=mock_client):
        rev = client.get("/api/locations/reverse?latitude=8.96&longitude=77.31")
        assert rev.status_code == 200
        assert rev.json()["name"] == "8.960, 77.310"

