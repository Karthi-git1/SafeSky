"""Schemas for Smart Daily Planner."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class PlannerRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=200)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"
    focus_notes: Optional[str] = Field(default=None, max_length=500)


class PlannerActivity(BaseModel):
    suggested_activity: str
    recommended_time: str
    reason: str
    precautions: str
    environmental_context: str


class DailyPlanContent(BaseModel):
    summary: str
    morning: List[PlannerActivity] = Field(default_factory=list)
    afternoon: List[PlannerActivity] = Field(default_factory=list)
    evening: List[PlannerActivity] = Field(default_factory=list)
    forecast_window_note: str


class PlannerResponse(BaseModel):
    ai_available: bool
    model_used: Optional[str] = None
    location_name: str
    aqi_standard: Literal["US_AQI", "CPCB_AQI"]
    plan: Optional[DailyPlanContent] = None
    error_detail: Optional[str] = None
    generated_at: str
    data_source: str

