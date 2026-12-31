"""Diagnostics support for Vacation Mode."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import VacationModeConfigEntry
from .models import VacationModeData

TO_REDACT = frozenset(
    {
        "latitude",
        "longitude",
        "city",
        "state",
        "display_name",
        "location",
        "place",
        # The epicentres are public, so a few distances pinpoint the traveller.
        "distance_km",
    }
)


def _serialize_value(value: Any) -> Any:
    """Convert dates and datetimes into JSON-safe strings."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_value(item) for item in value]
    return value


def _serialize_data(data: VacationModeData | None) -> dict[str, Any] | None:
    """Build a JSON-serializable summary of the coordinator data."""
    if data is None:
        return None
    return {
        "latitude": data.latitude,
        "longitude": data.longitude,
        "distance_home": data.distance_home,
        "trip_start": _serialize_value(data.trip_start),
        "geocoding": (
            {
                "country": data.place.country,
                "country_code": data.place.country_code,
                "region_code": data.place.region_code,
                "city": data.place.city,
                "state": data.place.state,
                "display_name": data.place.display_name,
            }
            if data.place
            else None
        ),
        "country": (
            {
                "country_code": data.country.country_code,
                "iso3": data.country.iso3,
                "currency": data.country.currency,
            }
            if data.country
            else None
        ),
        "weather": (
            {
                "timezone": data.weather.timezone,
                "utc_offset_seconds": data.weather.utc_offset_seconds,
                "elevation": data.weather.elevation,
                "sunrise": _serialize_value(data.weather.sunrise),
                "sunset": _serialize_value(data.weather.sunset),
                "current": _serialize_value(data.weather.current),
                "daily_count": len(data.weather.daily),
                "hourly_count": len(data.weather.hourly),
            }
            if data.weather
            else None
        ),
        "air_quality": _serialize_value(data.air_quality),
        "marine": _serialize_value(data.marine.current) if data.marine else None,
        "tide": (
            {
                "level_count": len(data.marine.tide.levels),
                "extreme_count": len(data.marine.tide.extremes),
            }
            if data.marine and data.marine.tide
            else None
        ),
        "holidays": (
            {
                "country_code": data.holidays.country_code,
                "count": len(data.holidays.holidays),
                "today": (
                    {
                        "day": data.holidays.today.day.isoformat(),
                        "name": data.holidays.today.name,
                        "local_name": data.holidays.today.local_name,
                        "nationwide": data.holidays.today.nationwide,
                        "counties": list(data.holidays.today.counties),
                    }
                    if data.holidays.today
                    else None
                ),
                "next": (
                    {
                        "day": data.holidays.next.day.isoformat(),
                        "name": data.holidays.next.name,
                        "local_name": data.holidays.next.local_name,
                        "nationwide": data.holidays.next.nationwide,
                        "counties": list(data.holidays.next.counties),
                    }
                    if data.holidays.next
                    else None
                ),
            }
            if data.holidays
            else None
        ),
        "currency": (
            {
                "base": data.currency.base,
                "target": data.currency.target,
                "rate": data.currency.rate,
                "day": _serialize_value(data.currency.day),
            }
            if data.currency
            else None
        ),
        "advisory": (
            {
                "level": data.advisory.level,
                "country_name": data.advisory.country_name,
                "last_modified": _serialize_value(data.advisory.last_modified),
            }
            if data.advisory
            else None
        ),
        "earthquakes": (
            {
                "count": data.earthquakes.count,
                "events": [
                    {
                        "magnitude": event.magnitude,
                        "place": event.place,
                        "time": _serialize_value(event.time),
                        "distance_km": event.distance_km,
                    }
                    for event in data.earthquakes.events[:10]
                ],
            }
            if data.earthquakes
            else None
        ),
        # No names or distances: together they would reveal the location.
        "natural_events": (
            [
                {"category": event.category, "alert_level": event.alert_level}
                for event in data.natural_events
            ]
            if data.natural_events is not None
            else None
        ),
        # The latitudes would reveal the location as well.
        "aurora": (
            {
                "kp_index": data.aurora.activity.kp_index,
                "observed_at": _serialize_value(data.aurora.activity.observed_at),
                "probability": data.aurora.probability,
                "nowcast_at": _serialize_value(data.aurora.activity.nowcast_at),
                "forecast_count": len(data.aurora.activity.kp_forecast),
                "activity": data.aurora.activity_level,
                "limited_by": data.aurora.limited_by,
                "chance": data.aurora.chance,
                "nights": [
                    {"chance": night.chance, "limited_by": night.limited_by}
                    for night in data.aurora.nights
                ],
            }
            if data.aurora
            else None
        ),
        "errors": dict(data.errors),
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: VacationModeConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry with location details redacted."""
    coordinator = entry.runtime_data
    return {
        "config_entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "modules": coordinator.modules,
        "last_update_success": coordinator.last_update_success,
        "failing_sources": sorted(coordinator._failing_sources),  # noqa: SLF001
        "data": async_redact_data(_serialize_data(coordinator.data), TO_REDACT),
    }
