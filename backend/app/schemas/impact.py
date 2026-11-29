"""Schemas for Environmental Impact Tracker."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


VehicleType = Literal["car_small", "car_suv", "motorcycle"]
FuelType = Literal["petrol", "diesel", "hybrid", "cng", "electric"]
AlternativeMode = Literal[
    "public_bus",
    "metro_rail",
    "commuter_train",
    "electric_bus",
    "carpool",
    "walking",
    "cycling",
    "e_bike",
    "remote_work",
]


class ImpactCalculateRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, max_length=120)
    distance_km: float = Field(..., gt=0, le=1000, description="Daily round-trip distance in km")
    vehicle_type: VehicleType
    fuel_type: FuelType
    passengers: int = Field(default=1, ge=1, le=8)
    alternative_mode: AlternativeMode
    trips_per_week: int = Field(default=5, ge=1, le=7)
    carpool_passengers: int = Field(default=3, ge=2, le=7)
    save_activity: bool = True


class ImpactPeriodMetrics(BaseModel):
    daily: float
    weekly: float
    monthly: float


class ImpactCalculateResponse(BaseModel):
    inputs: dict
    baseline_emissions_kg: ImpactPeriodMetrics
    alternative_emissions_kg: ImpactPeriodMetrics
    avoided_emissions_kg: ImpactPeriodMetrics
    reduction_percentage: float
    assumptions: List[str]
    sources: List[str]
    saved_to_history: bool = False

