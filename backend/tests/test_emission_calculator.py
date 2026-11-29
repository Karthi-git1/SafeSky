"""Unit tests for verified backend CO2e emission calculation engine."""

import pytest
from app.services.emission_calculator import calculate_commute_impact


def test_commute_avoided_emissions_formula():
    result = calculate_commute_impact(
        distance_km=20.0,
        vehicle_type="car_small",
        fuel_type="petrol",
        passengers=1,
        alternative_mode="metro_rail",
        trips_per_week=5,
    )
    # 20 * 0.148 = 2.96 kg baseline; 20 * 0.029 = 0.58 kg metro; avoided = 2.38 kg/day
    assert result["baseline_emissions_kg"]["daily"] == pytest.approx(2.96, abs=0.01)
    assert result["alternative_emissions_kg"]["daily"] == pytest.approx(0.58, abs=0.01)
    assert result["avoided_emissions_kg"]["daily"] == pytest.approx(2.38, abs=0.01)
    assert result["avoided_emissions_kg"]["weekly"] == pytest.approx(11.9, abs=0.05)
    assert result["reduction_percentage"] == pytest.approx(80.4, abs=0.2)
    assert len(result["sources"]) >= 2


def test_carpool_divides_baseline_by_occupants():
    result = calculate_commute_impact(
        distance_km=10.0,
        vehicle_type="car_suv",
        fuel_type="petrol",
        passengers=1,
        alternative_mode="carpool",
        trips_per_week=5,
        carpool_passengers=4,
    )
    # 10 * 0.212 = 2.12 baseline; 2.12 / 4 = 0.53 carpool; avoided = 1.59
    assert result["baseline_emissions_kg"]["daily"] == pytest.approx(2.12, abs=0.01)
    assert result["alternative_emissions_kg"]["daily"] == pytest.approx(0.53, abs=0.01)
    assert result["avoided_emissions_kg"]["daily"] == pytest.approx(1.59, abs=0.01)


def test_unsupported_vehicle_fuel_raises_error():
    with pytest.raises(ValueError):
        calculate_commute_impact(
            distance_km=10.0,
            vehicle_type="motorcycle",
            fuel_type="diesel",
            passengers=1,
            alternative_mode="cycling",
        )

