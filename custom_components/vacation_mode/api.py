"""Async clients for the free data sources used by Vacation Mode."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from email.utils import parsedate_to_datetime
import html
import json
import logging
import math
import re
import time
from typing import Any
import unicodedata
from weakref import WeakKeyDictionary
from xml.etree import ElementTree

import aiohttp
from aiohttp import ClientSession
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance as location_distance

from .aurora import KP_INTERVAL, LOWEST_CELL_LATITUDE
from .const import (
    ADVISORY_NONE,
    ADVISORY_PARTIAL,
    ADVISORY_SITUATION,
    ADVISORY_WARNING,
    CATEGORY_CYCLONE,
    CATEGORY_DROUGHT,
    CATEGORY_FLOOD,
    CATEGORY_VOLCANO,
    CATEGORY_WILDFIRE,
    COORD_PRECISION_AIR_QUALITY,
    COORD_PRECISION_GEOCODE,
    COORD_PRECISION_MARINE,
    COORD_PRECISION_WEATHER,
    DEFAULT_TRAVEL_ADVICE_SOURCE,
    EARTHQUAKE_RADIUS_KM,
    GDACS_ALERT_GREEN,
    GDACS_ALERT_LEVELS,
    NATURAL_EVENT_RADIUS_KM,
    REQUEST_TIMEOUT,
    TRAVEL_ADVICE_SOURCE_UK,
)
from .models import (
    AuroraActivity,
    Earthquake,
    EarthquakeInfo,
    ExchangeRates,
    Holiday,
    HolidayInfo,
    KpForecast,
    MarineData,
    NaturalEvent,
    Place,
    TravelAdvisory,
    WeatherData,
)
from .tide import build_tide

_LOGGER = logging.getLogger(__name__)

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
NAGER_URL = "https://date.nager.at/api/v3/PublicHolidays"
EXCHANGE_RATE_URL = "https://open.er-api.com/v6/latest"
TRAVEL_ADVICE_URL = "https://www.auswaertiges-amt.de/opendata/travelwarning"
TRAVEL_ADVICE_PAGE_URL = "https://www.auswaertiges-amt.de/de/ReiseUndSicherheit"
UK_FCDO_API_URL = "https://www.gov.uk/api/content/foreign-travel-advice"
UK_FCDO_PAGE_URL = "https://www.gov.uk/foreign-travel-advice"
# Worldwide lists: which part of them is of interest stays private.
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson"
GDACS_URL = "https://www.gdacs.org/xml/rss.xml"
AURORA_URL = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
AURORA_OVATION_URL = "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
AURORA_FORECAST_URL = (
    "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"
)

# Country codes whose English name in countries.yaml differs from the GOV.UK slug.
_FCDO_SLUGS: dict[str, str] = {
    "BS": "the-bahamas",
    "CD": "democratic-republic-of-the-congo",
    "CI": "cote-d-ivoire",
    "GM": "the-gambia",
    "KN": "st-kitts-and-nevis",
    "LC": "st-lucia",
    "MM": "myanmar",
    "MO": "macao",
    "ST": "sao-tome-and-principe",
    "TR": "turkey",
    "US": "usa",
    "VC": "st-vincent-and-the-grenadines",
}


DEFAULT_USER_AGENT = "ha-vacation-mode (+https://github.com/olzeug/ha-vacation-mode)"

CURRENT_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "is_day",
    "precipitation",
    "weather_code",
    "cloud_cover",
    "pressure_msl",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "uv_index",
    "snow_depth",
    "snowfall",
)
HOURLY_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "precipitation_probability",
    "weather_code",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "wind_gusts_10m",
    "uv_index",
    "is_day",
)
DAILY_FIELDS = (
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "apparent_temperature_max",
    "sunrise",
    "sunset",
    "uv_index_max",
    "precipitation_sum",
    "precipitation_probability_max",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
    "wind_direction_10m_dominant",
    "snowfall_sum",
)
AIR_QUALITY_FIELDS = (
    "european_aqi",
    "us_aqi",
    "pm10",
    "pm2_5",
    "carbon_monoxide",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "ozone",
    "alder_pollen",
    "birch_pollen",
    "grass_pollen",
    "mugwort_pollen",
    "olive_pollen",
    "ragweed_pollen",
)
MARINE_FIELDS = (
    "sea_surface_temperature",
    "wave_height",
    "wave_period",
    "wave_direction",
    "swell_wave_height",
    "swell_wave_period",
    "swell_wave_direction",
)
SEA_LEVEL_FIELD = "sea_level_height_msl"
# Yesterday is needed to know the tide before the current one.
SEA_LEVEL_PAST_DAYS = 1
SEA_LEVEL_FORECAST_DAYS = 4

# GDACS also lists earthquakes, which the USGS reports faster and in more detail.
_GDACS_CATEGORIES: dict[str, tuple[str, str]] = {
    "TC": (CATEGORY_CYCLONE, "Tropical cyclone"),
    "FL": (CATEGORY_FLOOD, "Flood"),
    "VO": (CATEGORY_VOLCANO, "Volcanic eruption"),
    "WF": (CATEGORY_WILDFIRE, "Wildfire"),
    "DR": (CATEGORY_DROUGHT, "Drought"),
}
_GDACS_NAMESPACES = {
    "gdacs": "http://www.gdacs.org",
    "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
}

# NOAA restarts the running Kp estimate at zero every three hours and lets it
# build up again, so only the maximum of a full interval is meaningful.
_KP_WINDOW = timedelta(hours=3)
_KP_MAX_AGE = timedelta(hours=6)

# The advisory article is HTML. Every country page starts with the same
# boilerplate info box, which is dropped before the text is shortened.
ADVISORY_SUMMARY_LENGTH = 400
ADVISORY_CHANGES_LENGTH = 100
_ADVISORY_INFO_BOX = re.compile(
    r"^\s*(?:<div>\s*)?<blockquote\b.*?</blockquote>", re.DOTALL
)
_ADVISORY_HEADING = re.compile(r"</h\d>", re.IGNORECASE)
_ADVISORY_LINE_BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)
_ADVISORY_TAG = re.compile(r"<[^>]+>")
_ADVISORY_LOOSE_PUNCTUATION = re.compile(r"\s+([,.;:!?])")

# Nominatim's usage policy allows at most one request per second.
NOMINATIM_MIN_INTERVAL = 1.0
_nominatim_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = (
    WeakKeyDictionary()
)
_nominatim_last_call = 0.0


def _get_nominatim_lock() -> asyncio.Lock:
    """Return the Nominatim rate-limit lock bound to the running event loop."""
    loop = asyncio.get_running_loop()
    lock = _nominatim_locks.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        _nominatim_locks[loop] = lock
    return lock


class VacationModeApiError(Exception):
    """Raised when a data source cannot be queried."""

    def __init__(self, message: str, *, status: int | None = None) -> None:
        """Initialise the API error."""
        super().__init__(message)
        self.status = status


async def _fetch[T](
    session: ClientSession,
    url: str,
    read: Callable[[aiohttp.ClientResponse], Awaitable[T]],
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> T:
    """Request a document and turn every failure into an API error."""
    try:
        async with session.get(
            url,
            params=params,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
        ) as response:
            if response.status != 200:
                raise VacationModeApiError(
                    f"{url} returned HTTP {response.status}", status=response.status
                )
            return await read(response)
    except TimeoutError as err:
        raise VacationModeApiError(f"{url} timed out") from err
    except aiohttp.ClientError as err:
        raise VacationModeApiError(f"{url} failed: {err}") from err
    except ValueError as err:
        raise VacationModeApiError(f"{url} returned invalid JSON: {err}") from err


async def _fetch_json(
    session: ClientSession,
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    """Fetch and decode a JSON document."""
    return await _fetch(
        session,
        url,
        lambda response: response.json(content_type=None),
        params,
        headers,
    )


def _number(value: Any) -> float | None:
    """Return a finite number, also from the strings some sources send."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _parse_utc(value: Any) -> datetime | None:
    """Parse an ISO timestamp, treating a missing offset as UTC."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _parse_http_date(value: str) -> datetime | None:
    """Parse a timestamp such as "Thu, 31 Dec 2026 02:17:00 GMT"."""
    try:
        return parsedate_to_datetime(value).astimezone(UTC)
    except ValueError:
        return None


async def _async_tzinfo(offset_seconds: int, timezone_name: str | None) -> tzinfo:
    """Resolve the IANA timezone name, falling back to a fixed UTC offset."""
    if timezone_name and (resolved := await dt_util.async_get_time_zone(timezone_name)):
        return resolved
    return timezone(timedelta(seconds=offset_seconds))


def _parse_local(value: str | None, tz: tzinfo) -> datetime | None:
    """Parse a naive Open-Meteo timestamp as local time of the target location."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).replace(tzinfo=tz)
    except ValueError:
        return None


def _round_coords(
    latitude: float, longitude: float, precision: int
) -> tuple[float, float]:
    """Round coordinates to limit the precision sent to external APIs."""
    return round(latitude, precision), round(longitude, precision)


def _series(payload: dict[str, Any], section: str, key: str) -> list[Any]:
    """Return one series of a time indexed Open-Meteo section."""
    values = payload.get(section, {}).get(key)
    return values if isinstance(values, list) else []


async def async_get_forecast(
    session: ClientSession, latitude: float, longitude: float
) -> WeatherData:
    """Fetch current conditions and the 7 day forecast from Open-Meteo."""
    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_WEATHER)
    payload = await _fetch_json(
        session,
        FORECAST_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "current": ",".join(CURRENT_FIELDS),
            "hourly": ",".join(HOURLY_FIELDS),
            "daily": ",".join(DAILY_FIELDS),
            "timezone": "auto",
            "forecast_days": 7,
        },
    )
    if not isinstance(payload, dict) or "current" not in payload:
        raise VacationModeApiError("Open-Meteo returned an unexpected payload")

    offset = int(payload.get("utc_offset_seconds") or 0)
    timezone_name = payload.get("timezone")
    tz = await _async_tzinfo(
        offset, timezone_name if isinstance(timezone_name, str) else None
    )
    current = {key: payload["current"].get(key) for key in CURRENT_FIELDS}

    times = _series(payload, "daily", "time")
    daily = [
        {
            "datetime": _parse_local(f"{day}T00:00", tz),
            "weather_code": _at(payload, "daily", "weather_code", index),
            "native_temperature": _at(payload, "daily", "temperature_2m_max", index),
            "native_templow": _at(payload, "daily", "temperature_2m_min", index),
            "native_apparent_temperature": _at(
                payload, "daily", "apparent_temperature_max", index
            ),
            "uv_index": _at(payload, "daily", "uv_index_max", index),
            "native_precipitation": _at(payload, "daily", "precipitation_sum", index),
            "precipitation_probability": _at(
                payload, "daily", "precipitation_probability_max", index
            ),
            "native_wind_speed": _at(payload, "daily", "wind_speed_10m_max", index),
            "native_wind_gust_speed": _at(
                payload, "daily", "wind_gusts_10m_max", index
            ),
            "wind_bearing": _at(payload, "daily", "wind_direction_10m_dominant", index),
            "snowfall_sum": _at(payload, "daily", "snowfall_sum", index),
            "sunrise": _parse_local(_at(payload, "daily", "sunrise", index), tz),
            "sunset": _parse_local(_at(payload, "daily", "sunset", index), tz),
        }
        for index, day in enumerate(times)
    ]

    hourly_times = _series(payload, "hourly", "time")
    hourly = [
        {
            "datetime": _parse_local(stamp, tz),
            "weather_code": _at(payload, "hourly", "weather_code", index),
            "native_temperature": _at(payload, "hourly", "temperature_2m", index),
            "native_apparent_temperature": _at(
                payload, "hourly", "apparent_temperature", index
            ),
            "humidity": _at(payload, "hourly", "relative_humidity_2m", index),
            "uv_index": _at(payload, "hourly", "uv_index", index),
            "native_precipitation": _at(payload, "hourly", "precipitation", index),
            "precipitation_probability": _at(
                payload, "hourly", "precipitation_probability", index
            ),
            "cloud_coverage": _at(payload, "hourly", "cloud_cover", index),
            "native_wind_speed": _at(payload, "hourly", "wind_speed_10m", index),
            "native_wind_gust_speed": _at(payload, "hourly", "wind_gusts_10m", index),
            "wind_bearing": _at(payload, "hourly", "wind_direction_10m", index),
            "is_day": _at(payload, "hourly", "is_day", index),
        }
        for index, stamp in enumerate(hourly_times)
    ]

    first_day = daily[0] if daily else {}
    raw_elevation = payload.get("elevation")
    elevation = (
        float(raw_elevation)
        if isinstance(raw_elevation, (int, float))
        and not isinstance(raw_elevation, bool)
        else None
    )
    return WeatherData(
        current=current,
        daily=daily,
        hourly=hourly,
        sunrise=first_day.get("sunrise"),
        sunset=first_day.get("sunset"),
        utc_offset_seconds=offset,
        timezone=payload.get("timezone"),
        elevation=elevation,
    )


def _at(payload: dict[str, Any], section: str, key: str, index: int) -> Any:
    """Return one value of a time indexed series, or None when absent."""
    values = _series(payload, section, key)
    if index < len(values):
        return values[index]
    return None


async def async_get_air_quality(
    session: ClientSession, latitude: float, longitude: float
) -> dict[str, float | None]:
    """Fetch air quality and pollen values from Open-Meteo."""
    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_AIR_QUALITY)
    payload = await _fetch_json(
        session,
        AIR_QUALITY_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "current": ",".join(AIR_QUALITY_FIELDS),
            "timezone": "auto",
        },
    )
    current = payload.get("current") if isinstance(payload, dict) else None
    if not isinstance(current, dict):
        raise VacationModeApiError("Air quality API returned an unexpected payload")
    return {key: current.get(key) for key in AIR_QUALITY_FIELDS}


def _sea_levels(payload: dict[str, Any]) -> list[tuple[datetime, float]]:
    """Read the hourly sea level, skipping hours the model does not cover."""
    return [
        (dt_util.utc_from_timestamp(stamp), level)
        for stamp, raw in zip(
            _series(payload, "hourly", "time"),
            _series(payload, "hourly", SEA_LEVEL_FIELD),
            strict=False,
        )
        if (level := _number(raw)) is not None and isinstance(stamp, (int, float))
    ]


async def async_get_marine(
    session: ClientSession, latitude: float, longitude: float
) -> MarineData | None:
    """Fetch sea conditions and tides, or None when the location is not coastal."""
    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_MARINE)
    try:
        payload = await _fetch_json(
            session,
            MARINE_URL,
            {
                "latitude": lat,
                "longitude": lon,
                "current": ",".join(MARINE_FIELDS),
                "hourly": SEA_LEVEL_FIELD,
                "past_days": SEA_LEVEL_PAST_DAYS,
                "forecast_days": SEA_LEVEL_FORECAST_DAYS,
                # Unlike local times these stay unambiguous on clock changes.
                "timeformat": "unixtime",
            },
        )
    except VacationModeApiError as err:
        # Inland coordinates are answered with HTTP 400 rather than empty data.
        if err.status == 400:
            _LOGGER.debug("No marine data for %s/%s: %s", lat, lon, err)
            return None
        raise

    current = payload.get("current") if isinstance(payload, dict) else None
    if not isinstance(current, dict):
        return None
    values = {key: current.get(key) for key in MARINE_FIELDS}
    tide = build_tide(_sea_levels(payload))
    if tide is None and all(value is None for value in values.values()):
        return None
    return MarineData(current=values, tide=tide)


async def async_reverse_geocode(
    session: ClientSession,
    latitude: float,
    longitude: float,
    language: str,
    user_agent: str | None = None,
) -> Place:
    """Resolve coordinates to a place using Nominatim."""
    global _nominatim_last_call  # noqa: PLW0603

    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_GEOCODE)
    lock = _get_nominatim_lock()
    async with lock:
        elapsed = time.monotonic() - _nominatim_last_call
        if NOMINATIM_MIN_INTERVAL > 0 and 0 <= elapsed < NOMINATIM_MIN_INTERVAL:
            await asyncio.sleep(NOMINATIM_MIN_INTERVAL - elapsed)
        try:
            payload = await _fetch_json(
                session,
                NOMINATIM_URL,
                {
                    "lat": lat,
                    "lon": lon,
                    "format": "jsonv2",
                    "zoom": 10,
                    "accept-language": language,
                },
                {"User-Agent": user_agent or DEFAULT_USER_AGENT},
            )
        finally:
            _nominatim_last_call = time.monotonic()

    if not isinstance(payload, dict) or "address" not in payload:
        raise VacationModeApiError("Nominatim returned an unexpected payload")

    address = payload["address"]
    country_code = address.get("country_code")
    region_code = _extract_region_code(address)
    return Place(
        country=address.get("country"),
        country_code=country_code.upper() if country_code else None,
        city=address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("municipality"),
        state=address.get("state"),
        display_name=payload.get("display_name"),
        region_code=region_code,
    )


def _extract_region_code(address: dict[str, Any]) -> str | None:
    """Extract the ISO 3166-2 region code from a Nominatim address dict."""
    if isinstance(lvl4 := address.get("ISO3166-2-lvl4"), str) and lvl4:
        return lvl4.upper()
    for key in sorted(address):
        if key.startswith("ISO3166-2-lvl"):
            value = address.get(key)
            if isinstance(value, str) and value:
                return value.upper()
    return None


async def async_get_holidays_of_year(
    session: ClientSession, country_code: str, year: int, region_code: str | None
) -> list[Holiday]:
    """Fetch the public holidays of one year that apply to the region."""
    region = region_code.upper() if region_code else None
    payload = await _fetch_json(session, f"{NAGER_URL}/{year}/{country_code}")
    holidays: list[Holiday] = []
    for item in payload if isinstance(payload, list) else ():
        try:
            day = date.fromisoformat(item["date"])
        except (KeyError, TypeError, ValueError):
            continue
        raw_counties = item.get("counties")
        counties = (
            tuple(
                county.upper()
                for county in raw_counties
                if isinstance(county, str) and county
            )
            if isinstance(raw_counties, list)
            else ()
        )
        nationwide = bool(item.get("global", True))
        if not nationwide and counties and (region is None or region not in counties):
            continue
        holidays.append(
            Holiday(
                day=day,
                name=item.get("name") or "",
                local_name=item.get("localName") or item.get("name") or "",
                nationwide=nationwide,
                counties=counties,
            )
        )
    return holidays


async def async_get_holidays(
    session: ClientSession,
    country_code: str,
    today: date,
    *,
    region_code: str | None = None,
) -> HolidayInfo:
    """Fetch public holidays for the current and next year from Nager.Date."""
    holidays = await async_get_holidays_of_year(
        session, country_code, today.year, region_code
    )
    try:
        holidays += await async_get_holidays_of_year(
            session, country_code, today.year + 1, region_code
        )
    except VacationModeApiError as err:
        # Next year is frequently not published yet.
        _LOGGER.debug("No holidays for %s/%s: %s", country_code, today.year + 1, err)

    holidays.sort(key=lambda holiday: holiday.day)
    return HolidayInfo(
        country_code=country_code,
        holidays=holidays,
        today=next((h for h in holidays if h.day == today), None),
        next=next((h for h in holidays if h.day >= today), None),
    )


async def async_get_exchange_rates(session: ClientSession, base: str) -> ExchangeRates:
    """Fetch every exchange rate of a currency from open.er-api.com."""
    payload = await _fetch_json(session, f"{EXCHANGE_RATE_URL}/{base}")
    rates = payload.get("rates") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("result") != "success"
        or not isinstance(rates, dict)
    ):
        raise VacationModeApiError(f"No exchange rates for {base}")

    try:
        day = datetime.fromtimestamp(payload["time_last_update_unix"], tz=UTC).date()
    except (KeyError, TypeError, ValueError, OSError):
        day = None
    return ExchangeRates(
        base=base,
        rates={
            code: rate
            for code, raw in rates.items()
            if (rate := _number(raw)) is not None and rate > 0
        }
        | {base: 1.0},
        day=day,
    )


def _plain_text(value: str | None, limit: int) -> str | None:
    """Condense one HTML block of an advisory into a short plain text."""
    if not value:
        return None
    text = _ADVISORY_INFO_BOX.sub("", value, count=1)
    text = _ADVISORY_HEADING.sub(": ", text)
    text = html.unescape(_ADVISORY_TAG.sub(" ", text))
    text = _ADVISORY_LOOSE_PUNCTUATION.sub(r"\1", " ".join(text.split()))
    if len(text) <= limit:
        return text or None
    return f"{text[:limit].rsplit(' ', 1)[0].rstrip(' ,.;:')} …"


def _advisory_changes(value: str | None) -> str | None:
    """Flatten the list of recent edits into a single line."""
    parts = [
        part
        for raw in _ADVISORY_LINE_BREAK.split(value or "")
        if (part := _plain_text(raw, ADVISORY_CHANGES_LENGTH))
    ]
    if not parts:
        return None
    heading, *changes = parts
    return f"{heading} {', '.join(changes)}" if changes else heading


def _advisory_level(entry: dict[str, Any]) -> str:
    """Derive a single advisory level from the Foreign Office flags."""
    if entry.get("warning"):
        return ADVISORY_WARNING
    if entry.get("partialWarning"):
        return ADVISORY_PARTIAL
    if entry.get("situationWarning") or entry.get("situationPartWarning"):
        return ADVISORY_SITUATION
    return ADVISORY_NONE


async def _async_advisory_details(
    session: ClientSession, content_id: str
) -> tuple[str | None, str | None]:
    """Fetch the article of one advisory and return its summary and changes."""
    payload = await _fetch_json(session, f"{TRAVEL_ADVICE_URL}/{content_id}")
    response = payload.get("response") if isinstance(payload, dict) else None
    entry = response.get(content_id) if isinstance(response, dict) else None
    if not isinstance(entry, dict):
        raise VacationModeApiError(f"No advisory article for {content_id}")
    return (
        _plain_text(entry.get("content"), ADVISORY_SUMMARY_LENGTH),
        _advisory_changes(entry.get("lastChanges")),
    )


def _fcdo_slug(country_code: str, country_name: str | None) -> str | None:
    """Resolve the GOV.UK travel advice slug for a country."""
    if slug := _FCDO_SLUGS.get(country_code.upper()):
        return slug
    if not country_name:
        return None
    ascii_name = (
        unicodedata.normalize("NFKD", country_name)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-") or None


def _fcdo_advisory_level(alert_status: Any) -> str:
    """Derive a single advisory level from the UK FCDO alert_status list."""
    if not isinstance(alert_status, list):
        return ADVISORY_NONE
    statuses = {str(item) for item in alert_status}
    if statuses & {
        "avoid_all_travel_to_whole_country",
        "avoid_all_but_essential_travel_to_whole_country",
    }:
        return ADVISORY_WARNING
    if statuses & {
        "avoid_all_travel_to_parts",
        "avoid_all_but_essential_travel_to_parts",
    }:
        return ADVISORY_PARTIAL
    return ADVISORY_NONE


async def _async_travel_advice_uk(
    session: ClientSession, country_code: str, country_name: str | None
) -> TravelAdvisory | None:
    """Fetch the UK FCDO travel advisory for a country."""
    code = country_code.upper()
    if code == "GB":
        return TravelAdvisory(
            level=ADVISORY_NONE,
            title=None,
            country_name="United Kingdom",
            summary=None,
            last_changes=None,
            last_modified=None,
            url=None,
        )

    slug = _fcdo_slug(code, country_name)
    if not slug:
        _LOGGER.debug("No UK FCDO slug for %s", code)
        return None

    url = f"{UK_FCDO_API_URL}/{slug}"
    try:
        async with session.get(
            url, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        ) as response:
            if response.status == 404:
                _LOGGER.debug("No UK FCDO travel advice entry for %s (%s)", code, slug)
                return None
            if response.status != 200:
                raise VacationModeApiError(f"{url} returned HTTP {response.status}")
            payload = await response.json(content_type=None)
    except TimeoutError as err:
        raise VacationModeApiError(f"{url} timed out") from err
    except aiohttp.ClientError as err:
        raise VacationModeApiError(f"{url} failed: {err}") from err
    except ValueError as err:
        raise VacationModeApiError(f"{url} returned invalid JSON: {err}") from err

    details = payload.get("details") if isinstance(payload, dict) else None
    if not isinstance(details, dict):
        raise VacationModeApiError("UK FCDO API returned an unexpected payload")

    country = details.get("country")
    resolved_name = (
        country.get("name") if isinstance(country, dict) else None
    ) or country_name
    updated = payload.get("public_updated_at") or details.get("updated_at")
    last_modified = (
        dt_util.parse_datetime(updated) if isinstance(updated, str) else None
    )
    base_path = payload.get("base_path")
    page_url = (
        f"https://www.gov.uk{base_path}"
        if isinstance(base_path, str) and base_path.startswith("/")
        else f"{UK_FCDO_PAGE_URL}/{slug}"
    )

    return TravelAdvisory(
        level=_fcdo_advisory_level(details.get("alert_status")),
        title=payload.get("title"),
        country_name=resolved_name,
        summary=_plain_text(payload.get("description"), ADVISORY_SUMMARY_LENGTH),
        last_changes=_plain_text(
            details.get("change_description"), ADVISORY_CHANGES_LENGTH
        ),
        last_modified=last_modified,
        url=page_url,
    )


async def _async_travel_advice_de(
    session: ClientSession, country_code: str, iso3: str | None
) -> TravelAdvisory | None:
    """Fetch the German Federal Foreign Office advisory for a country.

    Germany itself has no foreign travel advisory and is reported as
    ``ADVISORY_NONE`` without querying the endpoint. Other territories missing
    from a valid response return ``None`` rather than failing as a source error.
    """
    if country_code.upper() == "DE":
        return TravelAdvisory(
            level=ADVISORY_NONE,
            title=None,
            country_name="Deutschland",
            summary=None,
            last_changes=None,
            last_modified=None,
            url=None,
        )

    payload = await _fetch_json(session, TRAVEL_ADVICE_URL)
    response = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(response, dict):
        raise VacationModeApiError("Travel advice API returned an unexpected payload")

    wanted = {code for code in (iso3, country_code) if code}
    for content_id, entry in response.items():
        if not isinstance(entry, dict):
            continue
        codes = {
            str(entry.get(key)).upper()
            for key in ("iso3CountryCode", "countryCode")
            if entry.get(key)
        }
        if not codes & wanted:
            continue

        last_modified = None
        if (stamp := entry.get("lastModified")) is not None:
            last_modified = dt_util.utc_from_timestamp(int(stamp) / 1000)

        try:
            summary, last_changes = await _async_advisory_details(session, content_id)
        except VacationModeApiError as err:
            # The overview alone is still worth reporting.
            _LOGGER.debug("No advisory article for %s: %s", country_code, err)
            summary = last_changes = None

        return TravelAdvisory(
            level=_advisory_level(entry),
            title=entry.get("title"),
            country_name=entry.get("countryName"),
            summary=summary,
            last_changes=last_changes,
            last_modified=last_modified,
            url=f"{TRAVEL_ADVICE_PAGE_URL}/{content_id}",
        )

    _LOGGER.debug("No travel advice entry for %s", country_code)
    return None


async def async_get_travel_advice(
    session: ClientSession,
    country_code: str,
    iso3: str | None,
    *,
    source: str = DEFAULT_TRAVEL_ADVICE_SOURCE,
    country_name: str | None = None,
) -> TravelAdvisory | None:
    """Fetch a travel advisory from the configured provider."""
    if source == TRAVEL_ADVICE_SOURCE_UK:
        return await _async_travel_advice_uk(session, country_code, country_name)
    return await _async_travel_advice_de(session, country_code, iso3)


def _distance_km(
    latitude: float, longitude: float, other: tuple[float, float]
) -> float | None:
    """Return the distance to another point in kilometres."""
    metres = location_distance(latitude, longitude, *other)
    return round(metres / 1000, 1) if metres is not None else None


def _point(feature: dict[str, Any]) -> tuple[float, float] | None:
    """Return latitude and longitude of a GeoJSON point feature."""
    geometry = feature.get("geometry")
    if not isinstance(geometry, dict) or geometry.get("type") != "Point":
        return None
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or len(coordinates) < 2:
        return None
    longitude, latitude = _number(coordinates[0]), _number(coordinates[1])
    if latitude is None or longitude is None:
        return None
    return latitude, longitude


async def async_get_earthquakes(
    session: ClientSession, latitude: float, longitude: float
) -> EarthquakeInfo:
    """Fetch the worldwide USGS feed and keep the earthquakes in the vicinity."""
    payload = await _fetch_json(session, USGS_URL)
    features = payload.get("features") if isinstance(payload, dict) else None
    if not isinstance(features, list):
        raise VacationModeApiError("USGS returned an unexpected payload")

    events: list[Earthquake] = []
    for feature in features:
        if not isinstance(feature, dict) or (point := _point(feature)) is None:
            continue
        properties = feature.get("properties") or {}
        # The feed also contains quarry blasts and explosions.
        if properties.get("type", "earthquake") != "earthquake":
            continue
        magnitude = _number(properties.get("mag"))
        distance_km = _distance_km(latitude, longitude, point)
        if (
            magnitude is None
            or distance_km is None
            or distance_km > EARTHQUAKE_RADIUS_KM
        ):
            continue
        event_time = None
        if (stamp := _number(properties.get("time"))) is not None:
            event_time = dt_util.utc_from_timestamp(stamp / 1000)
        coordinates = feature["geometry"]["coordinates"]
        events.append(
            Earthquake(
                magnitude=magnitude,
                place=properties.get("place"),
                time=event_time,
                distance_km=distance_km,
                url=properties.get("url"),
                event_id=feature.get("id"),
                latitude=point[0],
                longitude=point[1],
                depth_km=_number(coordinates[2]) if len(coordinates) > 2 else None,
            )
        )

    events.sort(key=lambda event: event.magnitude, reverse=True)
    return EarthquakeInfo(
        count=len(events),
        strongest=events[0] if events else None,
        events=events,
    )


def _parse_gdacs(body: bytes) -> list[NaturalEvent]:
    """Read the current events from the GDACS feed."""
    events: list[NaturalEvent] = []
    for item in ElementTree.fromstring(body).iter("item"):

        def _text(tag: str, item: ElementTree.Element = item) -> str:
            return (item.findtext(tag, namespaces=_GDACS_NAMESPACES) or "").strip()

        event_type = _text("gdacs:eventtype").upper()
        event_id = _text("gdacs:eventid")
        latitude = _number(_text("geo:Point/geo:lat"))
        longitude = _number(_text("geo:Point/geo:long"))
        if (
            event_type not in _GDACS_CATEGORIES
            or not event_id
            or latitude is None
            or longitude is None
            # The feed keeps events for a while after they are over.
            or _text("gdacs:iscurrent").lower() != "true"
        ):
            continue

        category, label = _GDACS_CATEGORIES[event_type]
        # Cyclones and volcanoes have names, the others are told apart by country.
        # A drought is "named" after its country and year.
        proper_name = _text("gdacs:eventname") if event_type in ("TC", "VO") else ""
        country = _text("gdacs:country")
        if proper_name:
            name = f"{label} {proper_name}"
        elif country:
            name = f"{label} in {country}"
        else:
            name = label
        alert_level = _text("gdacs:alertlevel").lower()
        severity = _text("gdacs:severity")
        events.append(
            NaturalEvent(
                event_id=f"{event_type}{event_id}",
                category=category,
                name=name,
                alert_level=(
                    alert_level
                    if alert_level in GDACS_ALERT_LEVELS
                    else GDACS_ALERT_GREEN
                ),
                latitude=latitude,
                longitude=longitude,
                distance_km=None,
                # Floods are always reported with a meaningless "Magnitude 0".
                severity=(severity if severity and severity != "Magnitude 0" else None),
                started=_parse_http_date(_text("gdacs:fromdate")),
                updated=_parse_http_date(_text("gdacs:datemodified")),
                url=_text("link").replace("http://", "https://", 1) or None,
            )
        )
    return events


async def async_get_natural_events(session: ClientSession) -> list[NaturalEvent]:
    """Fetch the worldwide list of current events from GDACS.

    The feed is the only complete source: the JSON API of GDACS either stops
    after 100 events or adds megabytes of polygons.
    """
    body = await _fetch(session, GDACS_URL, lambda response: response.read())
    try:
        return await asyncio.get_running_loop().run_in_executor(
            None, _parse_gdacs, body
        )
    except ElementTree.ParseError as err:
        raise VacationModeApiError(f"GDACS returned invalid data: {err}") from err


def natural_events_nearby(
    events: list[NaturalEvent], latitude: float, longitude: float
) -> list[NaturalEvent]:
    """Keep the events in the vicinity, most severe and closest first."""
    nearby = [
        (distance_km, event)
        for event in events
        if (
            distance_km := _distance_km(
                latitude, longitude, (event.latitude, event.longitude)
            )
        )
        is not None
        and distance_km <= NATURAL_EVENT_RADIUS_KM
    ]
    nearby.sort(
        key=lambda item: (-GDACS_ALERT_LEVELS.index(item[1].alert_level), item[0])
    )
    return [replace(event, distance_km=distance_km) for distance_km, event in nearby]


def _current_kp(payload: Any) -> tuple[float, datetime] | None:
    """Return the highest running Kp estimate of the last three hours."""
    entries = [
        (stamp, kp_index)
        for entry in (payload if isinstance(payload, list) else ())
        if isinstance(entry, dict)
        and (stamp := _parse_utc(entry.get("time_tag"))) is not None
        and (
            kp_index := _number(
                entry["estimated_kp"]
                if entry.get("estimated_kp") is not None
                else entry.get("kp_index")
            )
        )
        is not None
    ]
    if not entries:
        return None
    latest = max(stamp for stamp, _ in entries)
    if dt_util.utcnow() - latest > _KP_MAX_AGE:
        return None
    return (
        round(
            max(kp_index for stamp, kp_index in entries if latest - stamp < _KP_WINDOW),
            2,
        ),
        latest,
    )


def _kp_forecast(payload: Any) -> list[KpForecast]:
    """Read the Kp forecast, from objects as well as from the older table."""
    if not isinstance(payload, list):
        return []
    rows = payload
    if rows and isinstance(rows[0], list):
        header, *values = rows
        rows = [dict(zip(header, row, strict=False)) for row in values]
    forecast = [
        KpForecast(
            start=start, kp_index=kp_index, status=str(row.get("observed") or "")
        )
        for row in rows
        if isinstance(row, dict)
        and (start := _parse_utc(row.get("time_tag"))) is not None
        and (kp_index := _number(row.get("kp"))) is not None
    ]
    return sorted(forecast, key=lambda block: block.start)


def _parse_ovation(
    body: bytes,
) -> tuple[list[tuple[float, float, float]], datetime | None]:
    """Decode the global aurora grid and drop the cells without any aurora."""
    payload = json.loads(body)
    coordinates = payload.get("coordinates") if isinstance(payload, dict) else None
    if not isinstance(coordinates, list) or not coordinates:
        raise ValueError("no coordinates")
    try:
        cells = [
            (float(longitude), float(latitude), float(probability))
            for longitude, latitude, probability in coordinates
            # The published grid contains stray values along the equator.
            if probability > 0 and abs(latitude) >= LOWEST_CELL_LATITUDE
        ]
    except TypeError as err:
        raise ValueError("malformed grid") from err
    return cells, _parse_utc(payload.get("Forecast Time"))


async def _async_ovation(
    session: ClientSession,
) -> tuple[list[tuple[float, float, float]], datetime | None]:
    """Fetch the worldwide OVATION nowcast."""
    body = await _fetch(session, AURORA_OVATION_URL, lambda response: response.read())
    try:
        # Almost one megabyte of JSON, too much for the event loop.
        return await asyncio.get_running_loop().run_in_executor(
            None, _parse_ovation, body
        )
    except ValueError as err:
        raise VacationModeApiError(f"OVATION returned invalid data: {err}") from err


async def async_get_aurora(session: ClientSession) -> AuroraActivity:
    """Fetch the worldwide geomagnetic activity from NOAA SWPC.

    The Kp index is all that is strictly required. The nowcast and the forecast
    refine the estimate and may each fail on their own.
    """
    current, forecast_payload, ovation = await asyncio.gather(
        _fetch_json(session, AURORA_URL),
        _fetch_json(session, AURORA_FORECAST_URL),
        _async_ovation(session),
        return_exceptions=True,
    )
    for result in (current, forecast_payload, ovation):
        if isinstance(result, VacationModeApiError):
            _LOGGER.debug("Aurora source unavailable: %s", result)
        elif isinstance(result, BaseException):
            raise result

    forecast = _kp_forecast(forecast_payload)
    if (measured := _current_kp(current)) is not None:
        kp_index, observed_at = measured
    else:
        now = dt_util.utcnow()
        block = next(
            (b for b in forecast if b.start <= now < b.start + KP_INTERVAL), None
        )
        if block is None:
            if isinstance(current, VacationModeApiError):
                raise current
            raise VacationModeApiError("NOAA SWPC response contained no Kp index")
        kp_index, observed_at = block.kp_index, block.start

    nowcast, nowcast_at = ovation if isinstance(ovation, tuple) else (None, None)
    return AuroraActivity(
        kp_index=kp_index,
        observed_at=observed_at,
        nowcast=nowcast,
        nowcast_at=nowcast_at,
        kp_forecast=forecast,
    )
