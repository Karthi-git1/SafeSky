"""Environmental Impact Tracker routes using verified backend formulas."""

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
    """Expose documented emission factor tables for UI transparency."""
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
    """Compute verified baseline, alternative, and avoided CO2e commute emissions."""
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

