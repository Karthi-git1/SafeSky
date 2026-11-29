"""Schemas for air quality, weather, forecasts, and location search."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


AqiStandardType = Literal["US_AQI", "CPCB_AQI"]


class AqiClassificationSchema(BaseModel):
    standard: AqiStandardType
    standard_label: str
    value: Optional[int] = None
    category: str
    severity_level: int
    health_guidance: str
    dominant_pollutant: Optional[str] = None
    note: Optional[str] = None


class PollutantsSchema(BaseModel):
    pm2_5: Optional[float] = Field(default=None, description="PM2.5 in ug/m3")
    pm10: Optional[float] = Field(default=None, description="PM10 in ug/m3")
    carbon_monoxide: Optional[float] = Field(default=None, description="CO in ug/m3")
    nitrogen_dioxide: Optional[float] = Field(default=None, description="NO2 in ug/m3")
    sulphur_dioxide: Optional[float] = Field(default=None, description="SO2 in ug/m3")
    ozone: Optional[float] = Field(default=None, description="O3 in ug/m3")


class AirQualityResponse(BaseModel):
    latitude: float
    longitude: float
    timezone: str
    last_updated: str
    fetched_at: str
    data_source: str
    us_aqi: Optional[float] = None
    european_aqi: Optional[float] = None
    cpcb_aqi: Optional[int] = None
    active_classification: AqiClassificationSchema
    us_classification: AqiClassificationSchema
    cpcb_classification: AqiClassificationSchema
    pollutants: PollutantsSchema


class WeatherResponse(BaseModel):
    latitude: float
    longitude: float
    timezone: str
    last_updated: str
    fetched_at: str
    data_source: str
    temperature_c: Optional[float] = None
    apparent_temperature_c: Optional[float] = None
    humidity_percent: Optional[float] = None
    wind_speed_kmh: Optional[float] = None
    wind_direction_deg: Optional[float] = None
    wind_direction_cardinal: Optional[str] = None
    weather_code: Optional[int] = None
    weather_condition: str


class HourlyForecastPoint(BaseModel):
    time: str
    us_aqi: Optional[float] = None
    european_aqi: Optional[float] = None
    cpcb_aqi: Optional[int] = None
    active_aqi: Optional[int] = None
    active_category: Optional[str] = None
    pm2_5: Optional[float] = None
    pm10: Optional[float] = None
    ozone: Optional[float] = None
    nitrogen_dioxide: Optional[float] = None
    temperature_c: Optional[float] = None
    humidity_percent: Optional[float] = None
    wind_speed_kmh: Optional[float] = None


class AirQualityForecastResponse(BaseModel):
    latitude: float
    longitude: float
    standard: AqiStandardType
    timezone: str
    fetched_at: str
    data_source: str
    hourly: List[HourlyForecastPoint]


class LocationResult(BaseModel):
    name: str
    display_name: str
    latitude: float
    longitude: float
    country: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None

