"""Schemas for Sustainable Living suggestions."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class SustainableRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=200)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"
    selected_habits: List[str] = Field(..., min_length=1, max_length=15)
    custom_context: Optional[str] = Field(default=None, max_length=600)


class SustainableAlternative(BaseModel):
    current_habit: str
    suggested_alternative: str
    environmental_benefit: str
    exposure_vs_emissions_note: str
    practical_steps: List[str] = Field(default_factory=list)
    limitations: str


class SustainableContent(BaseModel):
    summary: str
    exposure_vs_emissions_overview: str
    alternatives: List[SustainableAlternative] = Field(default_factory=list)


class SustainableResponse(BaseModel):
    ai_available: bool
    model_used: Optional[str] = None
    suggestions: Optional[SustainableContent] = None
    error_detail: Optional[str] = None
    generated_at: str

