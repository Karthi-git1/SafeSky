"""Schemas for Indoor Air Advisor and Product Guidance."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class IndoorAdviceRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=200)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"
    room_description: str = Field(..., min_length=3, max_length=1200)
    pollution_sources: List[str] = Field(default_factory=list, max_length=15)
    has_air_purifier: Optional[bool] = None
    humidity_issue: Optional[Literal["normal", "humid", "dry", "unknown"]] = "unknown"


class IndoorActionItem(BaseModel):
    topic: str
    recommendation: str
    why_it_helps: str
    precaution: str


class ProductCategoryGuidance(BaseModel):
    category: str
    what_it_does: str
    who_benefits: str
    important_specifications: str
    how_to_choose: str
    usage_instructions: str
    maintenance_requirements: str
    safety_precautions: str
    limitations: str


class IndoorAdviceContent(BaseModel):
    summary: str
    ventilation_guidance: str
    actions: List[IndoorActionItem] = Field(default_factory=list)
    plant_limitations_note: str
    recommended_product_categories: List[ProductCategoryGuidance] = Field(default_factory=list)


class IndoorAdviceResponse(BaseModel):
    ai_available: bool
    model_used: Optional[str] = None
    advice: Optional[IndoorAdviceContent] = None
    error_detail: Optional[str] = None
    outdoor_context: Optional[dict] = None
    generated_at: str

