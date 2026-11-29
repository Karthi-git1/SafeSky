"""Environmental Impact Tracker routes using verified backend formulas.

This module provides transparent CO2e emission calculations for commute comparisons:
- Exposes documented emission factor tables from UK DESNZ/DEFRA and US EPA
- Calculates baseline, alternative, and avoided emissions deterministically
- Supports multiple vehicle types, fuel types, and sustainable alternatives
- Records calculations to user activity history for trend tracking
- Never delegates numerical calculations to AI for maximum transparency

All calculations use peer-reviewed emission factors and show complete assumptions.
"""

from fastapi import APIRouter, HTTPException

from app.database import db_manager
from app.schemas.impact import ImpactCalculateRequest, ImpactCalculateResponse
from app.services.emission_calculator import (
    ALTERNATIVE_FACTORS_KG_PER_PKM,
    VEHICLE_EMISSION_FACTORS_KG_PER_VKM,
    calculate_commute_impact,
)

router = APIRouter(prefix="/api/impact", tags=["Environmental Impact Tracker"])


@router.get("/factors")
async def get_emission_factors():
    """Expose documented emission factor tables for UI transparency.
    
    Returns complete emission factor tables used by the calculator, including
    vehicle factors (kg CO2e per vehicle-km) and alternative mode factors
    (kg CO2e per passenger-km) with source documentation.
    
    Returns:
        Dictionary containing:
            - vehicle_factors_kg_co2e_per_vkm: Vehicle emission factors by type/fuel
            - alternative_factors_kg_co2e_per_pkm: Alternative mode factors with notes
            - sources: List of authoritative data sources (UK DESNZ/DEFRA, US EPA)
            
    Example:
        GET /api/impact/factors
    """
    return {
        "vehicle_factors_kg_co2e_per_vkm": {
            f"{veh}:{fuel}": factor
            for (veh, fuel), factor in VEHICLE_EMISSION_FACTORS_KG_PER_VKM.items()
        },
        "alternative_factors_kg_co2e_per_pkm": {
            mode: {"factor": val, "note": note}
            for mode, (val, note) in ALTERNATIVE_FACTORS_KG_PER_PKM.items()
        },
        "sources": [
            "UK DESNZ / DEFRA Greenhouse Gas Reporting Conversion Factors",
            "US EPA Emission Factors for Greenhouse Gas Inventories",
        ],
    }


@router.post("/calculate", response_model=ImpactCalculateResponse)
async def calculate_impact(payload: ImpactCalculateRequest):
    """Calculate deterministic baseline, alternative, and avoided CO2e commute emissions.
    
    Performs transparent emission calculations using documented factors from UK DESNZ/DEFRA
    and US EPA, returning baseline emissions (current vehicle), alternative emissions
    (sustainable mode), and avoided emissions (the difference). Optionally saves to
    user activity history for tracking progress over time.
    
    Args:
        payload: ImpactCalculateRequest with vehicle details, alternative mode, and options
        
    Returns:
        ImpactCalculateResponse with daily/weekly/monthly emissions, reduction percentage,
        assumptions, and data sources
        
    Raises:
        HTTPException: 400 if vehicle/fuel combination or alternative mode is unsupported
        
    Example:
        POST /api/impact/calculate
        {"distance_km": 15, "vehicle_type": "car_small", "fuel_type": "petrol", ...}
    """
    try:
        result = calculate_commute_impact(
            distance_km=payload.distance_km,
            vehicle_type=payload.vehicle_type,
            fuel_type=payload.fuel_type,
            passengers=payload.passengers,
            alternative_mode=payload.alternative_mode,
            trips_per_week=payload.trips_per_week,
            carpool_passengers=payload.carpool_passengers,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    saved = False
    if payload.save_activity and payload.session_id:
        db_manager.log_user_activity(
            payload.session_id,
            {
                "type": "commute_comparison",
                **result,
            },
        )
        saved = True

    return ImpactCalculateResponse(**result, saved_to_history=saved)

