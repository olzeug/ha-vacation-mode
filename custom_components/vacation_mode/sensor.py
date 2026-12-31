"""Sensor platform for Vacation Mode."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

try:
    from homeassistant.const import UnitOfDensity

    MICROGRAMS_PER_CUBIC_METER = UnitOfDensity.MICROGRAMS_PER_CUBIC_METER
except ImportError:
    from homeassistant.const import (
        CONCENTRATION_MICROGRAMS_PER_CUBIC_METER as MICROGRAMS_PER_CUBIC_METER,
    )

if TYPE_CHECKING:
    try:
        from homeassistant.helpers.typing import Undefined
    except ImportError:
        from homeassistant.helpers.typing import UndefinedType as Undefined

from . import tide
from .const import (
    ADVISORY_LEVELS,
    AURORA_CHANCE_LEVELS,
    MODULE_AIR_QUALITY,
    MODULE_AURORA,
    MODULE_COUNTRY_INFO,
    MODULE_CURRENCY,
    MODULE_EARTHQUAKES,
    MODULE_HOLIDAYS,
    MODULE_MARINE,
    MODULE_TRAVEL_ADVICE,
    MODULE_WEATHER,
)
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .entity import VacationModeEntity, location_label
from .models import AuroraNight, TideExtreme, TideInfo, VacationModeData

POLLEN_FIELDS = (
    "alder_pollen",
    "birch_pollen",
    "grass_pollen",
    "mugwort_pollen",
    "olive_pollen",
    "ragweed_pollen",
)
POLLEN_UNIT = "grains/m³"

LOCAL_TIME_FORMAT = "%H:%M"

# How often time dependent sensors are recalculated between two updates.
TICK_MINUTES = list(range(0, 60, 10))


@dataclass(frozen=True, kw_only=True)
class VacationModeSensorDescription(SensorEntityDescription):
    """Describes a Vacation Mode sensor."""

    module: str | None = None
    value_fn: Callable[[VacationModeData], StateType | datetime | date]
    attributes_fn: Callable[[VacationModeData], Mapping[str, Any] | None] | None = None
    available_fn: Callable[[VacationModeData], bool] = lambda data: True
    # The value depends on the time of day, not only on new data.
    ticks: bool = False


def _current(data: VacationModeData, key: str) -> float | None:
    """Read a value from the current weather block."""
    if data.weather is None:
        return None
    return data.weather.current.get(key)


def _air(data: VacationModeData, key: str) -> float | None:
    """Read a value from the air quality block."""
    if data.air_quality is None:
        return None
    return data.air_quality.get(key)


def _marine(data: VacationModeData, key: str) -> float | None:
    """Read a value from the marine block."""
    if data.marine is None:
        return None
    return data.marine.current.get(key)


def _tide(data: VacationModeData) -> TideInfo | None:
    """Return the tide, if the location has a modelled sea level."""
    return data.marine.tide if data.marine else None


def _next_tide(data: VacationModeData, kind: str) -> TideExtreme | None:
    """Return the next high or low tide."""
    if (info := _tide(data)) is None:
        return None
    return tide.next_extreme(info, dt_util.utcnow(), kind)


def _next_tide_time(data: VacationModeData, kind: str) -> datetime | None:
    """Return the time of the next high or low tide."""
    return upcoming.time if (upcoming := _next_tide(data, kind)) else None


def _next_tide_attributes(
    data: VacationModeData, kind: str
) -> Mapping[str, Any] | None:
    """Return the expected height of the next high or low tide."""
    if (upcoming := _next_tide(data, kind)) is None:
        return None
    return {"height": upcoming.height}


def _sea_level(data: VacationModeData) -> float | None:
    """Return the modelled sea level right now."""
    info = _tide(data)
    return tide.level_at(info, dt_util.utcnow()) if info else None


def _tide_direction(data: VacationModeData) -> str | None:
    """Tell whether the water is rising or falling."""
    info = _tide(data)
    return tide.direction(info, dt_util.utcnow()) if info else None


def _tide_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """Range of the current tide and the next turning points."""
    if (info := _tide(data)) is None:
        return None
    now = dt_util.utcnow()
    return {
        "sea_level": tide.level_at(info, now),
        "tidal_range": tide.tidal_range(info, now),
        "upcoming": [
            {
                "type": extreme.kind,
                "time": _local_iso(data, extreme.time),
                "height": extreme.height,
            }
            for extreme in info.extremes
            if extreme.time > now
        ][:4],
    }


def _local_iso(data: VacationModeData, moment: datetime | None) -> str | None:
    """Format a timestamp in the timezone of the destination."""
    if moment is None:
        return None
    if data.destination_tz is not None:
        moment = moment.astimezone(data.destination_tz)
    return moment.isoformat()


def _pollen_max(data: VacationModeData) -> float | None:
    """Highest pollen concentration across all measured types."""
    if data.air_quality is None:
        return None
    values = [
        value
        for field in POLLEN_FIELDS
        if (value := data.air_quality.get(field)) is not None
    ]
    return max(values) if values else None


def _time_difference(data: VacationModeData) -> float | None:
    """Hours between the destination and the Home Assistant timezone."""
    if data.weather is None:
        return None
    local = dt_util.now().utcoffset()
    if local is None:
        return None
    return round((data.weather.utc_offset_seconds - local.total_seconds()) / 3600, 2)


def _local_time_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """Timezone details of the destination."""
    if data.weather is None:
        return None
    now = _destination_now(data)
    return {
        "timezone": data.weather.timezone,
        "utc_offset_seconds": data.weather.utc_offset_seconds,
        "local_time": now.strftime(LOCAL_TIME_FORMAT) if now else None,
    }


def _destination_now(data: VacationModeData) -> datetime | None:
    """Return the current wall clock time at the destination."""
    if data.destination_tz is None:
        return None
    return dt_util.utcnow().astimezone(data.destination_tz)


def _destination_today(data: VacationModeData) -> date:
    """Return the current calendar date at the destination."""
    if (now := _destination_now(data)) is not None:
        return now.date()
    return dt_util.now().date()


def _next_holiday_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """Date, weekday and remaining days of the upcoming public holiday."""
    if data.holidays is None or data.holidays.next is None:
        return None
    holiday = data.holidays.next
    return {
        "date": holiday.day.isoformat(),
        "days_until": (holiday.day - _destination_today(data)).days,
        "name": holiday.name,
        "local_name": holiday.local_name,
        "nationwide": holiday.nationwide,
    }


def _advisory_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """Details of the travel advisory, flagging stale cached data on errors."""
    if data.advisory is None:
        return None
    attrs: dict[str, Any] = {
        "title": data.advisory.title,
        "country": data.advisory.country_name,
        "summary": data.advisory.summary,
        "last_changes": data.advisory.last_changes,
        "last_modified": data.advisory.last_modified.isoformat()
        if data.advisory.last_modified
        else None,
        "url": data.advisory.url,
    }
    if (error := data.errors.get("advisory")) is not None:
        attrs["stale"] = True
        attrs["source_error"] = error
    return attrs


def _forecast_max(data: VacationModeData) -> float | None:
    """Highest temperature forecast for today."""
    if data.weather is None or not data.weather.daily:
        return None
    return data.weather.daily[0].get("native_temperature")


def _trip_duration_days(data: VacationModeData) -> int:
    """Whole days the tracked person has been away from home."""
    if data.trip_start is None:
        return 0
    return max(0, (dt_util.utcnow() - data.trip_start).days)


def _trip_duration_attributes(data: VacationModeData) -> Mapping[str, Any]:
    """Details of the current trip duration."""
    if data.trip_start is None:
        return {"away": False, "trip_start": None, "duration_hours": 0.0}
    elapsed_hours = max(
        0.0, (dt_util.utcnow() - data.trip_start).total_seconds() / 3600
    )
    return {
        "away": True,
        "trip_start": data.trip_start.isoformat(),
        "duration_hours": round(elapsed_hours, 1),
    }


def _snowfall_sum_today(data: VacationModeData) -> float | None:
    """Total snowfall forecast for today."""
    if data.weather is None or not data.weather.daily:
        return None
    return data.weather.daily[0].get("snowfall_sum")


def _aurora_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """Details of the geomagnetic activity and viewing estimate."""
    if data.aurora is None:
        return None
    aurora = data.aurora
    return {
        "chance": aurora.chance,
        "kp_index": aurora.activity.kp_index,
        "probability": aurora.probability,
        "activity": aurora.activity_level,
        "limited_by": aurora.limited_by,
        "min_latitude": aurora.min_latitude,
        "geomagnetic_latitude": aurora.geomagnetic_latitude,
        "observed_at": (
            aurora.activity.observed_at.isoformat()
            if aurora.activity.observed_at
            else None
        ),
        "is_dark": aurora.is_dark,
        "cloud_cover": aurora.cloud_cover,
    }


def _aurora_tonight(data: VacationModeData) -> AuroraNight | None:
    """Return the current or the coming night."""
    return data.aurora.nights[0] if data.aurora and data.aurora.nights else None


def _aurora_tonight_attributes(data: VacationModeData) -> Mapping[str, Any] | None:
    """When to look for the aurora tonight, and why it may be hidden."""
    if (night := _aurora_tonight(data)) is None:
        return None
    return {
        "best_time": _local_iso(data, night.best_time),
        "kp_index": night.kp_index,
        "cloud_cover": night.cloud_cover,
        "limited_by": night.limited_by,
        "dark_from": _local_iso(data, night.dark_from),
        "dark_until": _local_iso(data, night.dark_until),
    }


SENSORS: tuple[VacationModeSensorDescription, ...] = (
    VacationModeSensorDescription(
        key="distance_home",
        translation_key="distance_home",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.distance_home,
    ),
    VacationModeSensorDescription(
        key="country",
        translation_key="country",
        value_fn=lambda data: data.place.country if data.place else None,
        available_fn=lambda data: data.place is not None,
        attributes_fn=lambda data: (
            {
                "country_code": data.place.country_code,
                "city": data.place.city,
                "region": data.place.state,
                "location": data.place.display_name,
                "latitude": data.latitude,
                "longitude": data.longitude,
                "elevation": data.weather.elevation if data.weather else None,
            }
            if data.place
            else None
        ),
    ),
    # -- weather ----------------------------------------------------------
    # temperature, apparent_temperature, humidity, pressure, wind_speed and
    # uv_index are already exposed as attributes of the weather entity; only
    # values without an equivalent there get their own sensor.
    VacationModeSensorDescription(
        key="temperature_max",
        translation_key="temperature_max",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=_forecast_max,
        available_fn=lambda data: data.weather is not None,
    ),
    VacationModeSensorDescription(
        key="precipitation",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _current(data, "precipitation"),
        available_fn=lambda data: data.weather is not None,
    ),
    VacationModeSensorDescription(
        key="snow_depth",
        translation_key="snow_depth",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: _current(data, "snow_depth"),
        available_fn=lambda data: data.weather is not None,
        attributes_fn=lambda data: {
            "snowfall": _current(data, "snowfall"),
            "snowfall_sum_today": _snowfall_sum_today(data),
        },
    ),
    VacationModeSensorDescription(
        key="elevation",
        entity_registry_enabled_default=False,
        translation_key="elevation",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.weather.elevation if data.weather else None,
        available_fn=lambda data: (
            data.weather is not None and data.weather.elevation is not None
        ),
    ),
    VacationModeSensorDescription(
        key="sunrise",
        translation_key="sunrise",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.weather.sunrise if data.weather else None,
        available_fn=lambda data: data.weather is not None,
    ),
    VacationModeSensorDescription(
        key="sunset",
        translation_key="sunset",
        module=MODULE_WEATHER,
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.weather.sunset if data.weather else None,
        available_fn=lambda data: data.weather is not None,
    ),
    VacationModeSensorDescription(
        key="time_difference",
        translation_key="time_difference",
        module=MODULE_WEATHER,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=1,
        value_fn=_time_difference,
        attributes_fn=_local_time_attributes,
        available_fn=lambda data: data.weather is not None,
    ),
    # -- air quality ------------------------------------------------------
    VacationModeSensorDescription(
        key="air_quality_index",
        translation_key="air_quality_index",
        module=MODULE_AIR_QUALITY,
        device_class=SensorDeviceClass.AQI,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _air(data, "european_aqi"),
        available_fn=lambda data: data.air_quality is not None,
        attributes_fn=lambda data: {
            key: _air(data, key)
            for key in ("us_aqi", "pm2_5", "pm10", "ozone", "nitrogen_dioxide")
        },
    ),
    VacationModeSensorDescription(
        key="pm2_5",
        entity_registry_enabled_default=False,
        module=MODULE_AIR_QUALITY,
        device_class=SensorDeviceClass.PM25,
        native_unit_of_measurement=MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _air(data, "pm2_5"),
        available_fn=lambda data: data.air_quality is not None,
    ),
    VacationModeSensorDescription(
        key="pm10",
        entity_registry_enabled_default=False,
        module=MODULE_AIR_QUALITY,
        device_class=SensorDeviceClass.PM10,
        native_unit_of_measurement=MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _air(data, "pm10"),
        available_fn=lambda data: data.air_quality is not None,
    ),
    VacationModeSensorDescription(
        key="ozone",
        module=MODULE_AIR_QUALITY,
        device_class=SensorDeviceClass.OZONE,
        native_unit_of_measurement=MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _air(data, "ozone"),
        available_fn=lambda data: data.air_quality is not None,
    ),
    VacationModeSensorDescription(
        key="nitrogen_dioxide",
        module=MODULE_AIR_QUALITY,
        device_class=SensorDeviceClass.NITROGEN_DIOXIDE,
        native_unit_of_measurement=MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _air(data, "nitrogen_dioxide"),
        available_fn=lambda data: data.air_quality is not None,
    ),
    VacationModeSensorDescription(
        key="pollen",
        translation_key="pollen",
        module=MODULE_AIR_QUALITY,
        native_unit_of_measurement=POLLEN_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_pollen_max,
        available_fn=lambda data: data.air_quality is not None,
        attributes_fn=lambda data: {
            field: _air(data, field) for field in POLLEN_FIELDS
        },
    ),
    # -- marine -----------------------------------------------------------
    VacationModeSensorDescription(
        key="water_temperature",
        translation_key="water_temperature",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _marine(data, "sea_surface_temperature"),
        available_fn=lambda data: data.marine is not None,
    ),
    VacationModeSensorDescription(
        key="wave_height",
        translation_key="wave_height",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _marine(data, "wave_height"),
        available_fn=lambda data: data.marine is not None,
        attributes_fn=lambda data: {
            "wave_period": _marine(data, "wave_period"),
            "wave_direction": _marine(data, "wave_direction"),
            "swell_wave_height": _marine(data, "swell_wave_height"),
            "swell_wave_period": _marine(data, "swell_wave_period"),
            "swell_wave_direction": _marine(data, "swell_wave_direction"),
        },
    ),
    # -- tides ------------------------------------------------------------
    VacationModeSensorDescription(
        key="tide",
        translation_key="tide",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.ENUM,
        options=[tide.TIDE_RISING, tide.TIDE_FALLING],
        ticks=True,
        value_fn=_tide_direction,
        available_fn=lambda data: _tide(data) is not None,
        attributes_fn=_tide_attributes,
    ),
    VacationModeSensorDescription(
        key="sea_level",
        entity_registry_enabled_default=False,
        translation_key="sea_level",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        ticks=True,
        value_fn=_sea_level,
        available_fn=lambda data: _tide(data) is not None,
    ),
    VacationModeSensorDescription(
        key="next_high_tide",
        entity_registry_enabled_default=False,
        translation_key="next_high_tide",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.TIMESTAMP,
        ticks=True,
        value_fn=lambda data: _next_tide_time(data, tide.TIDE_HIGH),
        available_fn=lambda data: _tide(data) is not None,
        attributes_fn=lambda data: _next_tide_attributes(data, tide.TIDE_HIGH),
    ),
    VacationModeSensorDescription(
        key="next_low_tide",
        entity_registry_enabled_default=False,
        translation_key="next_low_tide",
        module=MODULE_MARINE,
        device_class=SensorDeviceClass.TIMESTAMP,
        ticks=True,
        value_fn=lambda data: _next_tide_time(data, tide.TIDE_LOW),
        available_fn=lambda data: _tide(data) is not None,
        attributes_fn=lambda data: _next_tide_attributes(data, tide.TIDE_LOW),
    ),
    # -- holidays ---------------------------------------------------------
    VacationModeSensorDescription(
        key="next_holiday",
        translation_key="next_holiday",
        module=MODULE_HOLIDAYS,
        value_fn=lambda data: (
            data.holidays.next.local_name
            if data.holidays and data.holidays.next
            else None
        ),
        available_fn=lambda data: data.holidays is not None,
        attributes_fn=_next_holiday_attributes,
    ),
    VacationModeSensorDescription(
        key="next_holiday_date",
        entity_registry_enabled_default=False,
        translation_key="next_holiday_date",
        module=MODULE_HOLIDAYS,
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda data: (
            data.holidays.next.day if data.holidays and data.holidays.next else None
        ),
        available_fn=lambda data: data.holidays is not None,
    ),
    # -- currency ---------------------------------------------------------
    VacationModeSensorDescription(
        key="exchange_rate",
        translation_key="exchange_rate",
        module=MODULE_CURRENCY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value_fn=lambda data: data.currency.rate if data.currency else None,
        available_fn=lambda data: data.currency is not None,
        attributes_fn=lambda data: (
            {
                "base_currency": data.currency.base,
                "local_currency": data.currency.target,
                "inverse_rate": round(1 / data.currency.rate, 4)
                if data.currency.rate
                else None,
                "date": data.currency.day.isoformat() if data.currency.day else None,
            }
            if data.currency
            else None
        ),
    ),
    # -- travel advice ----------------------------------------------------
    VacationModeSensorDescription(
        key="travel_advisory",
        translation_key="travel_advisory",
        module=MODULE_TRAVEL_ADVICE,
        device_class=SensorDeviceClass.ENUM,
        options=list(ADVISORY_LEVELS),
        value_fn=lambda data: data.advisory.level if data.advisory else None,
        available_fn=lambda data: data.advisory is not None,
        attributes_fn=_advisory_attributes,
    ),
    # -- earthquakes ------------------------------------------------------
    VacationModeSensorDescription(
        key="earthquake_count",
        translation_key="earthquake_count",
        module=MODULE_EARTHQUAKES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.earthquakes.count if data.earthquakes else None,
        available_fn=lambda data: data.earthquakes is not None,
        attributes_fn=lambda data: (
            {
                "events": [
                    {
                        "magnitude": event.magnitude,
                        "place": event.place,
                        "time": event.time.isoformat() if event.time else None,
                        "distance_km": event.distance_km,
                        "url": event.url,
                    }
                    for event in data.earthquakes.events[:10]
                ]
            }
            if data.earthquakes
            else None
        ),
    ),
    # -- aurora -----------------------------------------------------------
    VacationModeSensorDescription(
        key="aurora_kp",
        entity_registry_enabled_default=False,
        translation_key="aurora_kp",
        module=MODULE_AURORA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: data.aurora.activity.kp_index if data.aurora else None,
        available_fn=lambda data: data.aurora is not None,
        attributes_fn=_aurora_attributes,
    ),
    VacationModeSensorDescription(
        key="aurora_chance",
        translation_key="aurora_chance",
        module=MODULE_AURORA,
        device_class=SensorDeviceClass.ENUM,
        options=list(AURORA_CHANCE_LEVELS),
        value_fn=lambda data: data.aurora.chance if data.aurora else None,
        available_fn=lambda data: data.aurora is not None,
        attributes_fn=_aurora_attributes,
    ),
    VacationModeSensorDescription(
        key="aurora_tonight",
        translation_key="aurora_tonight",
        module=MODULE_AURORA,
        device_class=SensorDeviceClass.ENUM,
        options=list(AURORA_CHANCE_LEVELS),
        value_fn=lambda data: (
            night.chance if (night := _aurora_tonight(data)) else None
        ),
        available_fn=lambda data: _aurora_tonight(data) is not None,
        attributes_fn=_aurora_tonight_attributes,
    ),
    VacationModeSensorDescription(
        key="aurora_probability",
        entity_registry_enabled_default=False,
        translation_key="aurora_probability",
        module=MODULE_AURORA,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.aurora.probability if data.aurora else None,
        available_fn=lambda data: (
            data.aurora is not None and data.aurora.probability is not None
        ),
    ),
    # -- country info -----------------------------------------------------
    VacationModeSensorDescription(
        key="emergency_number",
        translation_key="emergency_number",
        module=MODULE_COUNTRY_INFO,
        value_fn=lambda data: (
            data.country.emergency.get("general") if data.country else None
        ),
        available_fn=lambda data: data.country is not None,
        attributes_fn=lambda data: (
            dict(data.country.emergency) if data.country else None
        ),
    ),
    VacationModeSensorDescription(
        key="plug_type",
        translation_key="plug_type",
        module=MODULE_COUNTRY_INFO,
        value_fn=lambda data: (
            ", ".join(data.country.plugs)
            if data.country and data.country.plugs
            else None
        ),
        available_fn=lambda data: data.country is not None,
        attributes_fn=lambda data: (
            {
                "plugs": data.country.plugs,
                "voltage": data.country.voltage,
                "frequency": data.country.frequency,
            }
            if data.country
            else None
        ),
    ),
    VacationModeSensorDescription(
        key="calling_code",
        translation_key="calling_code",
        module=MODULE_COUNTRY_INFO,
        value_fn=lambda data: data.country.calling_code if data.country else None,
        available_fn=lambda data: data.country is not None,
    ),
    VacationModeSensorDescription(
        key="capital",
        translation_key="capital",
        module=MODULE_COUNTRY_INFO,
        value_fn=lambda data: data.country.capital if data.country else None,
        available_fn=lambda data: data.country is not None,
    ),
    VacationModeSensorDescription(
        key="languages",
        translation_key="languages",
        module=MODULE_COUNTRY_INFO,
        value_fn=lambda data: (
            ", ".join(data.country.languages) or None if data.country else None
        ),
        available_fn=lambda data: data.country is not None,
        attributes_fn=lambda data: (
            {"languages": data.country.languages} if data.country else None
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VacationModeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors for the enabled modules."""
    coordinator = entry.runtime_data
    modules = coordinator.modules
    entities: list[SensorEntity] = [
        VacationModeSensor(coordinator, description)
        for description in SENSORS
        if description.module is None or modules.get(description.module)
    ]
    entities.append(VacationModeTripDurationSensor(coordinator))
    # The timezone of the destination comes with the forecast.
    if modules.get(MODULE_WEATHER):
        entities.append(VacationModeLocalTimeSensor(coordinator))
    async_add_entities(entities)


class VacationModeSensor(VacationModeEntity, SensorEntity):
    """A single value derived from the coordinator data."""

    entity_description: VacationModeSensorDescription

    def __init__(
        self,
        coordinator: VacationModeCoordinator,
        description: VacationModeSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_added_to_hass(self) -> None:
        """Follow the clock where the value changes between two updates."""
        await super().async_added_to_hass()
        if self.entity_description.ticks:
            self.async_on_remove(
                async_track_utc_time_change(
                    self.hass, self._handle_tick, minute=TICK_MINUTES, second=0
                )
            )

    @callback
    def _handle_tick(self, now: datetime) -> None:
        """Publish the value for the current time."""
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Return whether the source of this sensor delivered data."""
        return super().available and self.entity_description.available_fn(
            self.coordinator.data
        )

    @property
    def native_value(self) -> StateType | datetime | date:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the additional details of this sensor."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator.data)


class VacationModeLocalTimeSensor(VacationModeEntity, SensorEntity):
    """The wall clock time at the destination, ticking once a minute."""

    _attr_translation_key = "local_time"
    _attr_icon = "mdi:clock-time-four-outline"

    def __init__(self, coordinator: VacationModeCoordinator) -> None:
        """Initialise the sensor with the current destination in its name."""
        super().__init__(coordinator, "local_time")
        self._attr_translation_placeholders = {
            "location": location_label(coordinator.data)
        }

    @property
    def name(self) -> str | Undefined | None:
        """Return the translated name including the current destination.

        ``Entity.name`` memoises its result in the instance dict, which would
        freeze the name at the place the traveller was in when the entity was
        created. Dropping the memoised value applies the placeholder of the
        latest update. Without a known destination the placeholder is empty,
        hence the strip.
        """
        self.__dict__.pop("name", None)
        name = super().name
        return name.strip() if isinstance(name, str) else name

    @property
    def suggested_object_id(self) -> str | None:
        """Keep the destination out of the entity ID, it belongs in the name only.

        The default implementation derives the object ID from the name, which
        would bake the first destination into the entity ID forever.
        """
        return "Local time"

    @property
    def available(self) -> bool:
        """Return whether the forecast delivered a timezone."""
        return super().available and self.coordinator.data.destination_tz is not None

    @property
    def native_value(self) -> str | None:
        """Return the current time at the destination."""
        if (now := _destination_now(self.coordinator.data)) is None:
            return None
        return now.strftime(LOCAL_TIME_FORMAT)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the date and the timezone behind the clock."""
        data = self.coordinator.data
        if (now := _destination_now(data)) is None:
            return None
        return {
            "location": location_label(data),
            "timezone": data.weather.timezone if data.weather else None,
            "utc_offset": now.strftime("%z"),
            "date": now.date().isoformat(),
            "datetime": now.isoformat(),
        }

    async def async_added_to_hass(self) -> None:
        """Start ticking with the wall clock."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_utc_time_change(self.hass, self._handle_minute, second=0)
        )

    @callback
    def _handle_minute(self, now: datetime) -> None:
        """Publish the new minute."""
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Follow the traveller: refresh the name before writing the state."""
        self._attr_translation_placeholders = {
            "location": location_label(self.coordinator.data)
        }
        super()._handle_coordinator_update()


class VacationModeTripDurationSensor(VacationModeEntity, RestoreEntity, SensorEntity):
    """Whole days the tracked person has been away from home, persisted on restart."""

    _attr_translation_key = "trip_duration"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: VacationModeCoordinator) -> None:
        """Initialise the trip duration sensor."""
        super().__init__(coordinator, "trip_duration")

    async def async_added_to_hass(self) -> None:
        """Restore the trip start timestamp across Home Assistant restarts."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is None:
            return
        if not last_state.attributes.get("away"):
            return
        raw_start = last_state.attributes.get("trip_start")
        if not isinstance(raw_start, str):
            return
        if (parsed := dt_util.parse_datetime(raw_start)) is None:
            return
        self.coordinator.restore_trip_start(parsed)
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        """Return whole days away from home."""
        return _trip_duration_days(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any]:
        """Return the trip start timestamp and elapsed hours."""
        return _trip_duration_attributes(self.coordinator.data)
