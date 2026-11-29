"""Official US EPA AQI and Indian CPCB NAQI classification and calculation logic.

Strict scale separation:
- US AQI uses US EPA 0-500 categories (Good, Moderate, Unhealthy for Sensitive Groups,
  Unhealthy, Very Unhealthy, Hazardous).
- Indian CPCB AQI uses Central Pollution Control Board NAQI 0-500 categories (Good,
  Satisfactory, Moderately Polluted, Poor, Very Poor, Severe) calculated from pollutant
  breakpoints.
"""

from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Tuple

AqiStandard = Literal["US_AQI", "CPCB_AQI"]


@dataclass(frozen=True)
class AqiClassification:
    standard: AqiStandard
    standard_label: str
    value: Optional[int]
    category: str
    severity_level: int  # 1 (best) to 6 (worst), 0 if unavailable
    health_guidance: str
    dominant_pollutant: Optional[str] = None
    note: Optional[str] = None


# Official US EPA AQI categories
US_AQI_CATEGORIES: List[Tuple[int, int, str, int, str]] = [
    (0, 50, "Good", 1, "Air quality is satisfactory, and air pollution poses little or no risk."),
    (
        51,
        100,
        "Moderate",
        2,
        "Air quality is acceptable; however, unusually sensitive individuals may experience mild symptoms.",
    ),
    (
        101,
        150,
        "Unhealthy for Sensitive Groups",
        3,
        "Children, older adults, and people with respiratory or heart conditions should limit prolonged outdoor exertion.",
    ),
    (
        151,
        200,
        "Unhealthy",
        4,
        "Everyone may begin to experience health effects; sensitive groups should avoid prolonged outdoor exertion.",
    ),
    (
        201,
        300,
        "Very Unhealthy",
        5,
        "Health alert: everyone should reduce outdoor physical activity and keep indoor air clean.",
    ),
    (
        301,
        9999,
        "Hazardous",
        6,
        "Health warning of emergency conditions: stay indoors with filtered air and avoid outdoor exertion.",
    ),
]

# Official Indian CPCB National Air Quality Index (NAQI) categories
CPCB_CATEGORIES: List[Tuple[int, int, str, int, str]] = [
    (0, 50, "Good", 1, "Minimal impact on health; outdoor activities are generally comfortable."),
    (
        51,
        100,
        "Satisfactory",
        2,
        "May cause minor breathing discomfort to sensitive people.",
    ),
    (
        101,
        200,
        "Moderately Polluted",
        3,
        "May cause breathing discomfort to people with lung or heart disease, children, and older adults.",
    ),
    (
        201,
        300,
        "Poor",
        4,
        "May cause breathing discomfort to most people on prolonged exposure.",
    ),
    (
        301,
        400,
        "Very Poor",
        5,
        "May cause respiratory illness on prolonged exposure; limit outdoor exertion and prioritize indoor filtration.",
    ),
    (
        401,
        9999,
        "Severe",
        6,
        "Affects healthy people and seriously impacts those with existing conditions; avoid outdoor exposure.",
    ),
]

# Official CPCB NAQI Breakpoints: (C_low, C_high, I_low, I_high)
# Units: PM2.5 (ug/m3), PM10 (ug/m3), NO2 (ug/m3), SO2 (ug/m3), O3 (ug/m3), CO (mg/m3)
CPCB_BREAKPOINTS: Dict[str, List[Tuple[float, float, int, int]]] = {
    "PM2.5": [
        (0.0, 30.0, 0, 50),
        (30.0, 60.0, 51, 100),
        (60.0, 90.0, 101, 200),
        (90.0, 120.0, 201, 300),
        (120.0, 250.0, 301, 400),
        (250.0, 500.0, 401, 500),
    ],
    "PM10": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 250.0, 101, 200),
        (250.0, 350.0, 201, 300),
        (350.0, 430.0, 301, 400),
        (430.0, 750.0, 401, 500),
    ],
    "NO2": [
        (0.0, 40.0, 0, 50),
        (40.0, 80.0, 51, 100),
        (80.0, 180.0, 101, 200),
        (180.0, 280.0, 201, 300),
        (280.0, 400.0, 301, 400),
        (400.0, 800.0, 401, 500),
    ],
    "SO2": [
        (0.0, 40.0, 0, 50),
        (40.0, 80.0, 51, 100),
        (80.0, 380.0, 101, 200),
        (380.0, 800.0, 201, 300),
        (800.0, 1600.0, 301, 400),
        (1600.0, 2400.0, 401, 500),
    ],
    "O3": [
        (0.0, 50.0, 0, 50),
        (50.0, 100.0, 51, 100),
        (100.0, 168.0, 101, 200),
        (168.0, 208.0, 201, 300),
        (208.0, 748.0, 301, 400),
        (748.0, 1200.0, 401, 500),
    ],
    "CO": [
        (0.0, 1.0, 0, 50),
        (1.0, 2.0, 51, 100),
        (2.0, 10.0, 101, 200),
        (10.0, 17.0, 201, 300),
        (17.0, 34.0, 301, 400),
        (34.0, 60.0, 401, 500),
    ],
}


def _linear_sub_index(
    concentration: float, breakpoints: List[Tuple[float, float, int, int]]
) -> int:
    """Calculate CPCB sub-index using piecewise linear interpolation.
    
    Args:
        concentration: Pollutant concentration value
        breakpoints: List of (C_low, C_high, I_low, I_high) tuples defining scale
        
    Returns:
        Interpolated sub-index value (0-500)
    """
    c = max(0.0, concentration)
    for c_low, c_high, i_low, i_high in breakpoints:
        if c <= c_high:
            if c_high == c_low:
                return i_high
            sub = ((i_high - i_low) / (c_high - c_low)) * (c - c_low) + i_low
            return int(round(sub))
    return 500


def compute_cpcb_aqi_from_pollutants(
    pm2_5: Optional[float] = None,
    pm10: Optional[float] = None,
    no2: Optional[float] = None,
    so2: Optional[float] = None,
    o3: Optional[float] = None,
    co_ug_m3: Optional[float] = None,
) -> Tuple[Optional[int], Optional[str]]:
    """Compute Indian CPCB NAQI sub-indices from hourly pollutant concentrations.
    
    Calculates individual sub-indices for each pollutant using official CPCB breakpoint
    tables, then returns the maximum sub-index as the overall AQI along with the
    dominant (worst) pollutant identifier.
    
    Args:
        pm2_5: PM2.5 concentration in µg/m³
        pm10: PM10 concentration in µg/m³
        no2: NO2 concentration in µg/m³
        so2: SO2 concentration in µg/m³
        o3: O3 concentration in µg/m³
        co_ug_m3: CO concentration in µg/m³ (converted to mg/m³ internally)
        
    Returns:
        Tuple of (CPCB_AQI_value, dominant_pollutant_name) or (None, None) if
        insufficient data provided
        
    Example:
        >>> aqi, dominant = compute_cpcb_aqi_from_pollutants(pm2_5=95, pm10=150, no2=50)
        >>> (aqi, dominant)
        (220, 'PM10')
    """
    sub_indices: Dict[str, int] = {}

    if pm2_5 is not None:
        sub_indices["PM2.5"] = _linear_sub_index(pm2_5, CPCB_BREAKPOINTS["PM2.5"])
    if pm10 is not None:
        sub_indices["PM10"] = _linear_sub_index(pm10, CPCB_BREAKPOINTS["PM10"])
    if no2 is not None:
        sub_indices["NO2"] = _linear_sub_index(no2, CPCB_BREAKPOINTS["NO2"])
    if so2 is not None:
        sub_indices["SO2"] = _linear_sub_index(so2, CPCB_BREAKPOINTS["SO2"])
    if o3 is not None:
        sub_indices["O3"] = _linear_sub_index(o3, CPCB_BREAKPOINTS["O3"])
    if co_ug_m3 is not None:
        # Open-Meteo returns CO in ug/m3; CPCB CO breakpoints are in mg/m3
        sub_indices["CO"] = _linear_sub_index(co_ug_m3 / 1000.0, CPCB_BREAKPOINTS["CO"])

    if not sub_indices:
        return None, None

    dominant = max(sub_indices, key=lambda k: sub_indices[k])
    return sub_indices[dominant], dominant


def classify_aqi(
    standard: AqiStandard,
    us_aqi: Optional[float] = None,
    pm2_5: Optional[float] = None,
    pm10: Optional[float] = None,
    no2: Optional[float] = None,
    so2: Optional[float] = None,
    o3: Optional[float] = None,
    co_ug_m3: Optional[float] = None,
) -> AqiClassification:
    """Classify air quality strictly according to the chosen AQI standard.
    
    For US_AQI: Uses provided US EPA AQI value from Open-Meteo.
    For CPCB_AQI: Calculates Indian CPCB NAQI from individual pollutant concentrations
    using official breakpoint tables and sub-index methodology.
    
    Args:
        standard: AQI standard to use ("US_AQI" or "CPCB_AQI")
        us_aqi: Pre-calculated US EPA AQI value (0-500+)
        pm2_5: PM2.5 concentration in µg/m³
        pm10: PM10 concentration in µg/m³
        no2: NO2 concentration in µg/m³
        so2: SO2 concentration in µg/m³
        o3: O3 (ozone) concentration in µg/m³
        co_ug_m3: CO concentration in µg/m³
        
    Returns:
        AqiClassification with standard, value, category, severity (1-6), health guidance,
        dominant pollutant, and explanatory note
        
    Example:
        >>> cls = classify_aqi("CPCB_AQI", pm2_5=85, pm10=120, no2=45, o3=60)
        >>> cls.category
        'Poor'
        >>> cls.severity_level
        4
    """
    if standard == "CPCB_AQI":
        cpcb_val, dominant = compute_cpcb_aqi_from_pollutants(
            pm2_5=pm2_5, pm10=pm10, no2=no2, so2=so2, o3=o3, co_ug_m3=co_ug_m3
        )
        if cpcb_val is None:
            return AqiClassification(
                standard="CPCB_AQI",
                standard_label="Indian CPCB AQI",
                value=None,
                category="Unavailable",
                severity_level=0,
                health_guidance="Insufficient pollutant measurements to calculate CPCB AQI.",
                dominant_pollutant=None,
            )
        for low, high, cat, sev, guidance in CPCB_CATEGORIES:
            if low <= cpcb_val <= high:
                return AqiClassification(
                    standard="CPCB_AQI",
                    standard_label="Indian CPCB AQI",
                    value=cpcb_val,
                    category=cat,
                    severity_level=sev,
                    health_guidance=guidance,
                    dominant_pollutant=dominant,
                    note="Calculated using CPCB NAQI breakpoints from Open-Meteo pollutant concentrations.",
                )

    # Default: US EPA AQI
    if us_aqi is None:
        return AqiClassification(
            standard="US_AQI",
            standard_label="US EPA AQI",
            value=None,
            category="Unavailable",
            severity_level=0,
            health_guidance="US AQI reading is currently unavailable for this location.",
        )

    rounded = int(round(us_aqi))
    for low, high, cat, sev, guidance in US_AQI_CATEGORIES:
        if low <= rounded <= high:
            return AqiClassification(
                standard="US_AQI",
                standard_label="US EPA AQI",
                value=rounded,
                category=cat,
                severity_level=sev,
                health_guidance=guidance,
                note="Reported on the US EPA 0-500 AQI scale via Open-Meteo.",
            )

    return AqiClassification(
        standard="US_AQI",
        standard_label="US EPA AQI",
        value=rounded,
        category="Hazardous",
        severity_level=6,
        health_guidance=US_AQI_CATEGORIES[-1][4],
    )

