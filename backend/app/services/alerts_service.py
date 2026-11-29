"""Real-data environmental alerts generator (no fake or repeated alerts)."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.schemas.profile import AlertItem
from app.services.aqi_standards import AqiStandard, classify_aqi


def evaluate_alerts(
    air_quality: Dict[str, Any],
    forecast: Optional[Dict[str, Any]],
    profile: Optional[Dict[str, Any]],
    previous_reading: Optional[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    standard: AqiStandard,
) -> List[AlertItem]:
    """Generate non-redundant, real-data-driven notifications."""
    alerts: List[AlertItem] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    active_cls = air_quality.get("active_classification") or {}
    current_val = active_cls.get("value")
    current_sev = active_cls.get("severity_level", 0)
    current_cat = active_cls.get("category", "Unavailable")
    std_label = active_cls.get("standard_label", standard)
    source = air_quality.get("data_source", "Open-Meteo Air Quality API")

    # 1. Category worsened compared to previous stored reading for this session
    if previous_reading:
        prev_sev = previous_reading.get("severity_level", 0)
        prev_cat = previous_reading.get("category")
        if current_sev > prev_sev and prev_sev > 0:
            alerts.append(
                AlertItem(
                    id=f"worsened-{current_cat}-{air_quality.get('last_updated')}",
                    severity="danger" if current_sev >= 4 else "warning",
                    title="Air Quality Category Worsened",
                    message=f"{std_label} shifted from {prev_cat} to {current_cat} ({current_val}).",
                    reason="Detected by comparing live Open-Meteo readings against your previous logged condition.",
                    timestamp=air_quality.get("last_updated", now_iso),
                    source=source,
                )
            )

    # 2. Current conditions require additional precautions (especially for sensitive households)
    has_sensitive = bool(
        profile and (profile.get("has_children") or profile.get("has_elderly"))
    )
    if current_sev >= 4:
        alerts.append(
            AlertItem(
                id=f"current-high-{current_sev}-{air_quality.get('last_updated')}",
                severity="danger",
                title=f"Elevated Pollution Alert: {current_cat}",
                message=f"Current {std_label} is {current_val} ({current_cat}). Reduce prolonged outdoor activity and prioritize filtered indoor air.",
                reason=active_cls.get("health_guidance", "Elevated pollutant reading."),
                timestamp=air_quality.get("last_updated", now_iso),
                source=source,
            )
        )
    elif current_sev == 3 and has_sensitive:
        alerts.append(
            AlertItem(
                id=f"sensitive-group-{air_quality.get('last_updated')}",
                severity="warning",
                title="Sensitive Household Precaution",
                message=f"{std_label} is {current_val} ({current_cat}). Your profile notes children or older adults—consider lighter indoor activities.",
                reason="Live AQI reached sensitive-group threshold combined with household profile.",
                timestamp=air_quality.get("last_updated", now_iso),
                source=source,
            )
        )

    # 3. Forecasted pollution spike in the next 12 hours
    if forecast and forecast.get("hourly"):
        next_12 = forecast["hourly"][1:13]
        peak_point = max(
            (p for p in next_12 if p.get("active_aqi") is not None),
            key=lambda p: p["active_aqi"],
            default=None,
        )
        if peak_point and current_val is not None:
            peak_val = peak_point["active_aqi"]
            peak_cls = classify_aqi(
                standard,
                us_aqi=peak_point.get("us_aqi"),
                pm2_5=peak_point.get("pm2_5"),
                pm10=peak_point.get("pm10"),
                no2=peak_point.get("nitrogen_dioxide"),
                o3=peak_point.get("ozone"),
            )
            if peak_cls.severity_level > current_sev or (peak_val - current_val >= 25):
                alerts.append(
                    AlertItem(
                        id=f"forecast-spike-{peak_point.get('time')}",
                        severity="warning" if peak_cls.severity_level < 4 else "danger",
                        title="Forecasted Pollution Increase",
                        message=f"{std_label} is forecast to reach {peak_val} ({peak_cls.category}) around {peak_point.get('time')[-5:]}.",
                        reason="Derived from Open-Meteo 12-hour hourly forecast.",
                        timestamp=forecast.get("fetched_at", now_iso),
                        source=forecast.get("data_source", "Open-Meteo Forecast"),
                    )
                )

    # 4. Saved daily plan staleness / environmental shift check
    if latest_plan:
        created_at = latest_plan.get("created_at")
        plan_std = latest_plan.get("aqi_standard")
        needs_refresh = False
        refresh_reason = ""
        if isinstance(created_at, datetime):
            created_utc = (
                created_at.replace(tzinfo=timezone.utc)
                if created_at.tzinfo is None
                else created_at
            )
            if datetime.now(timezone.utc) - created_utc > timedelta(hours=6):
                needs_refresh = True
                refresh_reason = "Your saved daily plan is over 6 hours old."
        if plan_std and plan_std != standard:
            needs_refresh = True
            refresh_reason = f"Your active AQI standard changed to {std_label}."

        if needs_refresh:
            alerts.append(
                AlertItem(
                    id="plan-refresh-needed",
                    severity="info",
                    title="Daily Plan Update Recommended",
                    message="Conditions or preferences have changed since your last saved plan. Regenerate it in Smart Daily Planner.",
                    reason=refresh_reason,
                    timestamp=now_iso,
                    source="SafeSky Planner Monitor",
                )
            )

    return alerts

