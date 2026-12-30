"""Async clients for the free data sources used by Vacation Mode."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
import html
import logging
import re
import time
from typing import Any
import unicodedata
from weakref import WeakKeyDictionary

import aiohttp
from aiohttp import ClientSession
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance as location_distance

from .const import (
    ADVISORY_NONE,
    ADVISORY_PARTIAL,
    ADVISORY_SITUATION,
    ADVISORY_WARNING,
    AURORA_CHANCE_HIGH,
    AURORA_CHANCE_LOW,
    AURORA_CHANCE_MODERATE,
    AURORA_CHANCE_NONE,
    COORD_PRECISION_AIR_QUALITY,
    COORD_PRECISION_EARTHQUAKES,
    COORD_PRECISION_GEOCODE,
    COORD_PRECISION_MARINE,
    COORD_PRECISION_WEATHER,
    DEFAULT_TRAVEL_ADVICE_SOURCE,
    EARTHQUAKE_DAYS,
    EARTHQUAKE_MIN_MAGNITUDE,
    EARTHQUAKE_RADIUS_KM,
    REQUEST_TIMEOUT,
    TRAVEL_ADVICE_SOURCE_UK,
)
from .models import (
    AuroraInfo,
    CurrencyInfo,
    Earthquake,
    EarthquakeInfo,
    Holiday,
    HolidayInfo,
    Place,
    TravelAdvisory,
    WeatherData,
)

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
USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
AURORA_URL = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"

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


async def _fetch_json(
    session: ClientSession,
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    """Fetch and decode a JSON document."""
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
            return await response.json(content_type=None)
    except TimeoutError as err:
        raise VacationModeApiError(f"{url} timed out") from err
    except aiohttp.ClientError as err:
        raise VacationModeApiError(f"{url} failed: {err}") from err
    except ValueError as err:
        raise VacationModeApiError(f"{url} returned invalid JSON: {err}") from err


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


async def async_get_marine(
    session: ClientSession, latitude: float, longitude: float
) -> dict[str, float | None] | None:
    """Fetch marine conditions, or None when the location is not coastal."""
    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_MARINE)
    try:
        payload = await _fetch_json(
            session,
            MARINE_URL,
            {
                "latitude": lat,
                "longitude": lon,
                "current": ",".join(MARINE_FIELDS),
                "timezone": "auto",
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
    if all(value is None for value in values.values()):
        return None
    return values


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


async def async_get_holidays(
    session: ClientSession,
    country_code: str,
    today: date,
    *,
    region_code: str | None = None,
) -> HolidayInfo:
    """Fetch public holidays for the current and next year from Nager.Date."""
    normalized_region = region_code.upper() if region_code else None
    holidays: list[Holiday] = []
    for year in (today.year, today.year + 1):
        try:
            payload = await _fetch_json(session, f"{NAGER_URL}/{year}/{country_code}")
        except VacationModeApiError as err:
            if year == today.year:
                raise
            # Next year is frequently not published yet.
            _LOGGER.debug("No holidays for %s/%s: %s", country_code, year, err)
            continue
        if not isinstance(payload, list):
            continue
        for item in payload:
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
            if (
                not nationwide
                and counties
                and (normalized_region is None or normalized_region not in counties)
            ):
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

    holidays.sort(key=lambda holiday: holiday.day)
    return HolidayInfo(
        country_code=country_code,
        holidays=holidays,
        today=next((h for h in holidays if h.day == today), None),
        next=next((h for h in holidays if h.day >= today), None),
    )


async def async_get_exchange_rate(
    session: ClientSession, base: str, target: str
) -> CurrencyInfo:
    """Fetch the exchange rate between two currencies from open.er-api.com."""
    if base == target:
        return CurrencyInfo(base=base, target=target, rate=1.0, day=None)

    payload = await _fetch_json(session, f"{EXCHANGE_RATE_URL}/{base}")
    rates = payload.get("rates") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("result") != "success"
        or not isinstance(rates, dict)
        or target not in rates
    ):
        raise VacationModeApiError(f"No exchange rate for {base}/{target}")

    try:
        day = datetime.fromtimestamp(payload["time_last_update_unix"], tz=UTC).date()
    except (KeyError, TypeError, ValueError, OSError):
        day = None
    return CurrencyInfo(base=base, target=target, rate=float(rates[target]), day=day)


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


async def async_get_earthquakes(
    session: ClientSession, latitude: float, longitude: float
) -> EarthquakeInfo:
    """Fetch recent seismic events around the location from the USGS."""
    lat, lon = _round_coords(latitude, longitude, COORD_PRECISION_EARTHQUAKES)
    start = dt_util.utcnow() - timedelta(days=EARTHQUAKE_DAYS)
    payload = await _fetch_json(
        session,
        USGS_URL,
        {
            "format": "geojson",
            "latitude": lat,
            "longitude": lon,
            "maxradiuskm": EARTHQUAKE_RADIUS_KM,
            "starttime": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "minmagnitude": EARTHQUAKE_MIN_MAGNITUDE,
            "orderby": "magnitude",
        },
    )
    features = payload.get("features") if isinstance(payload, dict) else None
    if not isinstance(features, list):
        raise VacationModeApiError("USGS returned an unexpected payload")

    events: list[Earthquake] = []
    for feature in features:
        properties = feature.get("properties") or {}
        coordinates = (feature.get("geometry") or {}).get("coordinates") or []
        magnitude = properties.get("mag")
        if magnitude is None:
            continue
        event_time = None
        if (stamp := properties.get("time")) is not None:
            event_time = dt_util.utc_from_timestamp(stamp / 1000)
        distance_km = None
        if len(coordinates) >= 2:
            metres = location_distance(
                latitude, longitude, coordinates[1], coordinates[0]
            )
            distance_km = round(metres / 1000, 1) if metres is not None else None
        events.append(
            Earthquake(
                magnitude=float(magnitude),
                place=properties.get("place"),
                time=event_time,
                distance_km=distance_km,
                url=properties.get("url"),
            )
        )

    events.sort(key=lambda event: event.magnitude, reverse=True)
    return EarthquakeInfo(
        count=len(events),
        strongest=events[0] if events else None,
        events=events,
    )


def aurora_chance_for_location(kp_index: float, latitude: float) -> tuple[float, str]:
    """Estimate the minimum visible latitude and chance for the given Kp index."""
    min_latitude = round(max(40.0, 67.0 - 2.1 * kp_index), 1)
    abs_lat = abs(latitude)
    if abs_lat >= min_latitude + 4.0:
        return min_latitude, AURORA_CHANCE_HIGH
    if abs_lat >= min_latitude:
        return min_latitude, AURORA_CHANCE_MODERATE
    if abs_lat >= min_latitude - 4.0:
        return min_latitude, AURORA_CHANCE_LOW
    return min_latitude, AURORA_CHANCE_NONE


async def async_get_aurora(session: ClientSession, latitude: float) -> AuroraInfo:
    """Fetch the latest planetary K-index from NOAA SWPC."""
    payload = await _fetch_json(session, AURORA_URL)
    if not isinstance(payload, list) or not payload:
        raise VacationModeApiError("NOAA SWPC returned an unexpected payload")

    latest_entry: dict[str, Any] | None = None
    raw_kp: float | int | None = None
    for entry in reversed(payload):
        if not isinstance(entry, dict):
            continue
        candidate = entry.get("estimated_kp")
        if candidate is None:
            candidate = entry.get("kp_index")
        if isinstance(candidate, (int, float)) and not isinstance(candidate, bool):
            latest_entry = entry
            raw_kp = candidate
            break

    if latest_entry is None or raw_kp is None:
        raise VacationModeApiError("NOAA SWPC response contained no Kp index")

    kp_index = round(float(raw_kp), 2)
    observed_at = None
    if isinstance(time_tag := latest_entry.get("time_tag"), str):
        try:
            parsed = datetime.fromisoformat(time_tag.replace("Z", "+00:00"))
            observed_at = parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
        except ValueError:
            observed_at = None

    min_latitude, chance = aurora_chance_for_location(kp_index, latitude)
    return AuroraInfo(
        kp_index=kp_index,
        observed_at=observed_at,
        min_latitude=min_latitude,
        chance=chance,
    )
