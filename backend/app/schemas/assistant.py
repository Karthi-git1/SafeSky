"""Schemas for SafeSky AI Assistant chat and dynamic action cards."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    conversation_id: Optional[str] = Field(default=None, max_length=120)
    message: str = Field(..., min_length=1, max_length=1500)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=200)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"


class StructuredAssistantContent(BaseModel):
    reply: str
    situation_summary: Optional[str] = None
    what_it_means: Optional[str] = None
    recommended_actions: List[str] = Field(default_factory=list)
    precautions: List[str] = Field(default_factory=list)
    explanation: Optional[str] = None
    estimated_impact: Optional[str] = None
    data_sources_and_timestamps: List[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    conversation_id: str
    ai_available: bool
    model_used: Optional[str] = None
    structured: StructuredAssistantContent
    context_used: dict = Field(default_factory=dict)
    timestamp: str


class ActionCard(BaseModel):
    category: Literal["outdoor", "ventilation", "commute", "indoor"]
    title: str
    priority: Literal["low", "moderate", "high"]
    action: str
    reason: str
    precaution: str


class RecommendationsRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=120)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=200)
    aqi_standard: Literal["US_AQI", "CPCB_AQI"] = "US_AQI"
    force_refresh: bool = False


class RecommendationsResponse(BaseModel):
    ai_available: bool
    model_used: Optional[str] = None
    interpretation: str
    cards: List[ActionCard] = Field(default_factory=list)
    data_source: str
    data_timestamp: str

