"""Schemas for User Profile, Onboarding, History, and Alerts."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class UserProfilePayload(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    is_guest: bool = False
    display_name: Optional[str] = Field(default="Guest Explorer", max_length=80)
    city: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"
    family_size: Optional[int] = Field(default=None, ge=1, le=25)
    has_children: Optional[bool] = None
    has_elderly: Optional[bool] = None
    occupation: Optional[str] = Field(default=None, max_length=100)
    transport_preferences: List[str] = Field(default_factory=list, max_length=10)
    outdoor_exercise_habits: Optional[str] = Field(default=None, max_length=150)
    has_air_purifier: Optional[bool] = None
    environmental_concerns: List[str] = Field(default_factory=list, max_length=12)


class AlertItem(BaseModel):
    id: str
    severity: Literal["info", "warning", "danger"]
    title: str
    message: str
    reason: str
    timestamp: str
    source: str

