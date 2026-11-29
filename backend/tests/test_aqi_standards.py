"""Unit tests for US EPA AQI and Indian CPCB NAQI classifications."""

from app.services.aqi_standards import classify_aqi, compute_cpcb_aqi_from_pollutants


def test_us_aqi_categories_never_mix_with_cpcb():
    good = classify_aqi("US_AQI", us_aqi=42)
    assert good.standard == "US_AQI"
    assert good.category == "Good"
    assert good.severity_level == 1

    usg = classify_aqi("US_AQI", us_aqi=125)
    assert usg.category == "Unhealthy for Sensitive Groups"
    assert usg.severity_level == 3

    haz = classify_aqi("US_AQI", us_aqi=340)
    assert haz.category == "Hazardous"
    assert haz.severity_level == 6


def test_cpcb_aqi_calculation_and_categories():
    # PM2.5 = 45 ug/m3 falls in CPCB Satisfactory (51-100)
    val, dominant = compute_cpcb_aqi_from_pollutants(pm2_5=45.0, pm10=60.0)
    assert dominant == "PM2.5"
    assert 51 <= val <= 100

    cls = classify_aqi("CPCB_AQI", pm2_5=45.0, pm10=60.0)
    assert cls.standard == "CPCB_AQI"
    assert cls.category == "Satisfactory"

    # Severe PM2.5 = 260 ug/m3
    severe = classify_aqi("CPCB_AQI", pm2_5=260.0)
    assert severe.category == "Severe"
    assert severe.severity_level == 6


def test_unavailable_aqi_handled_gracefully():
    res = classify_aqi("US_AQI", us_aqi=None)
    assert res.value is None
    assert res.category == "Unavailable"
    assert res.severity_level == 0

