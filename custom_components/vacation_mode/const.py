"""Constants for the Vacation Mode integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "vacation_mode"
MANUFACTURER: Final = "Vacation Mode"

DEFAULT_SCAN_INTERVAL: Final = timedelta(minutes=30)
REQUEST_TIMEOUT: Final = 20

SERVICE_REFRESH: Final = "refresh"
SERVICE_CONVERT_CURRENCY: Final = "convert_currency"
SERVICE_GET_TIDES: Final = "get_tides"
SERVICE_GET_AURORA_FORECAST: Final = "get_aurora_forecast"
SERVICE_GET_COUNTRY_INFO: Final = "get_country_info"

CONF_PERSON_ENTITY: Final = "person_entity"
CONF_HOME_CURRENCY: Final = "home_currency"
CONF_MODULES: Final = "modules"
CONF_TRAVEL_ADVICE_SOURCE: Final = "travel_advice_source"

DEFAULT_HOME_CURRENCY: Final = "EUR"

TRAVEL_ADVICE_SOURCE_DE: Final = "auswaertiges_amt"
TRAVEL_ADVICE_SOURCE_UK: Final = "uk_fcdo"
TRAVEL_ADVICE_SOURCES: Final = (
    TRAVEL_ADVICE_SOURCE_DE,
    TRAVEL_ADVICE_SOURCE_UK,
)
DEFAULT_TRAVEL_ADVICE_SOURCE: Final = TRAVEL_ADVICE_SOURCE_DE

MODULE_WEATHER: Final = "weather"
MODULE_AIR_QUALITY: Final = "air_quality"
MODULE_MARINE: Final = "marine"
MODULE_HOLIDAYS: Final = "holidays"
MODULE_CURRENCY: Final = "currency"
MODULE_TRAVEL_ADVICE: Final = "travel_advice"
MODULE_EARTHQUAKES: Final = "earthquakes"
MODULE_NATURAL_EVENTS: Final = "natural_events"
MODULE_AURORA: Final = "aurora"
MODULE_COUNTRY_INFO: Final = "country_info"

MODULES: Final = (
    MODULE_WEATHER,
    MODULE_AIR_QUALITY,
    MODULE_MARINE,
    MODULE_HOLIDAYS,
    MODULE_CURRENCY,
    MODULE_TRAVEL_ADVICE,
    MODULE_EARTHQUAKES,
    MODULE_NATURAL_EVENTS,
    MODULE_AURORA,
    MODULE_COUNTRY_INFO,
)

# Modules that are of no use without a resolved country code.
COUNTRY_MODULES: Final = (
    MODULE_HOLIDAYS,
    MODULE_CURRENCY,
    MODULE_TRAVEL_ADVICE,
    MODULE_COUNTRY_INFO,
)

DEFAULT_MODULES: Final[dict[str, bool]] = {module: True for module in MODULES}

# Distance the tracked person has to move before location dependent data
# (reverse geocoding, weather, ...) is refetched.
LOCATION_CHANGE_THRESHOLD_M: Final = 10_000

# Outbound coordinate precision (decimal places) per external API.
# Raw GPS precision (~0.1–1 m) never leaves Home Assistant; each request is
# rounded to the coarsest precision that still yields accurate results.
COORD_PRECISION_WEATHER: Final = 2  # ~1.1 km at the equator
COORD_PRECISION_MARINE: Final = 2  # ~1.1 km (preserves coastal vs. inland)
COORD_PRECISION_GEOCODE: Final = 2  # ~1.1 km (city/region/border, no address)
COORD_PRECISION_AIR_QUALITY: Final = 1  # ~11 km (matches regional AQ models)

# Earthquakes come from the worldwide USGS feed "M2.5+, past 7 days", which
# defines the magnitude and the period. Only the radius is applied locally.
EARTHQUAKE_RADIUS_KM: Final = 500

# Storms, floods and the like affect a much larger area than an earthquake.
NATURAL_EVENT_RADIUS_KM: Final = 1000

GDACS_ALERT_GREEN: Final = "green"
GDACS_ALERT_ORANGE: Final = "orange"
GDACS_ALERT_RED: Final = "red"
GDACS_ALERT_LEVELS: Final = (
    GDACS_ALERT_GREEN,
    GDACS_ALERT_ORANGE,
    GDACS_ALERT_RED,
)

CATEGORY_EARTHQUAKE: Final = "earthquake"
CATEGORY_CYCLONE: Final = "tropical_cyclone"
CATEGORY_FLOOD: Final = "flood"
CATEGORY_VOLCANO: Final = "volcano"
CATEGORY_WILDFIRE: Final = "wildfire"
CATEGORY_DROUGHT: Final = "drought"

# Map markers: value of the `source` attribute, and an upper limit per kind so
# a swarm of aftershocks cannot flood the state machine.
MARKER_SOURCE: Final = DOMAIN
MAX_MARKERS: Final = 50

# Earthquakes worth an alert: strong ones anywhere in the radius, and moderate
# ones that are close enough to be felt.
EARTHQUAKE_ALERT_MAGNITUDE: Final = 5.0
EARTHQUAKE_ALERT_NEAR_MAGNITUDE: Final = 4.0
EARTHQUAKE_ALERT_NEAR_KM: Final = 100

EVENT_COUNTRY_CHANGED: Final = "country_changed"
EVENT_TRAVEL_ADVISORY: Final = "travel_advisory"
EVENT_EARTHQUAKE: Final = "earthquake"
EVENT_NATURAL_EVENT: Final = "natural_event"
WARNING_EVENT_TYPES: Final = (
    EVENT_TRAVEL_ADVISORY,
    EVENT_EARTHQUAKE,
    EVENT_NATURAL_EVENT,
)

# How far the calendar may be browsed into the past and future; every year is
# a separate request.
HOLIDAY_YEARS_AROUND: Final = 2

# Cache lifetimes for data that does not change on every poll.
TTL_HOLIDAYS: Final = timedelta(days=1)
TTL_HOLIDAYS_MISSING: Final = timedelta(hours=6)
TTL_TRAVEL_ADVICE: Final = timedelta(hours=6)
TTL_CURRENCY: Final = timedelta(hours=6)
TTL_GEOCODE: Final = timedelta(days=7)
TTL_AURORA: Final = timedelta(minutes=15)
TTL_NATURAL_EVENTS: Final = timedelta(minutes=25)

TAP_WATER_SAFE: Final = "safe"

AURORA_CHANCE_NONE: Final = "none"
AURORA_CHANCE_LOW: Final = "low"
AURORA_CHANCE_MODERATE: Final = "moderate"
AURORA_CHANCE_HIGH: Final = "high"
AURORA_CHANCE_LEVELS: Final = (
    AURORA_CHANCE_NONE,
    AURORA_CHANCE_LOW,
    AURORA_CHANCE_MODERATE,
    AURORA_CHANCE_HIGH,
)

ADVISORY_NONE: Final = "none"
ADVISORY_SITUATION: Final = "situation_notice"
ADVISORY_PARTIAL: Final = "partial_travel_warning"
ADVISORY_WARNING: Final = "travel_warning"
ADVISORY_LEVELS: Final = (
    ADVISORY_NONE,
    ADVISORY_SITUATION,
    ADVISORY_PARTIAL,
    ADVISORY_WARNING,
)
