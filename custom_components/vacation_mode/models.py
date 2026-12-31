"""Data containers shared between the coordinator and the platforms."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, tzinfo
from typing import Any


@dataclass(slots=True)
class Place:
    """Result of a reverse geocoding lookup."""

    country: str | None
    country_code: str | None
    city: str | None
    state: str | None
    display_name: str | None
    region_code: str | None = None


@dataclass(slots=True)
class CountryInfo:
    """Static per-country facts from the bundled data file."""

    country_code: str
    name_en: str
    name_de: str
    iso3: str | None
    currency: str | None
    emergency: dict[str, str]
    plugs: list[str]
    voltage: int | None
    frequency: int | None
    tap_water: str
    calling_code: str | None
    capital: str | None
    languages: list[str]


@dataclass(slots=True)
class WeatherData:
    """Normalised Open-Meteo forecast response."""

    current: dict[str, float | None]
    daily: list[dict[str, Any]]
    hourly: list[dict[str, Any]]
    sunrise: datetime | None
    sunset: datetime | None
    utc_offset_seconds: int
    timezone: str | None
    elevation: float | None = None


@dataclass(slots=True)
class TideExtreme:
    """A single high or low tide."""

    kind: str
    time: datetime
    height: float


@dataclass(slots=True)
class TideInfo:
    """Modelled sea level around the current day and its turning points."""

    levels: list[tuple[datetime, float]]
    extremes: list[TideExtreme]


@dataclass(slots=True)
class MarineData:
    """Current sea conditions together with the tide."""

    current: dict[str, float | None]
    tide: TideInfo | None = None


@dataclass(slots=True)
class Holiday:
    """A single public holiday."""

    day: date
    name: str
    local_name: str
    nationwide: bool
    counties: tuple[str, ...] = ()


@dataclass(slots=True)
class HolidayInfo:
    """Public holidays for the country the person is currently in."""

    country_code: str
    holidays: list[Holiday]
    today: Holiday | None
    next: Holiday | None


@dataclass(slots=True)
class ExchangeRates:
    """Every published rate for one base currency."""

    base: str
    rates: dict[str, float]
    day: date | None


@dataclass(slots=True)
class CurrencyInfo:
    """Exchange rate between the home and the local currency."""

    base: str
    target: str
    rate: float
    day: date | None


@dataclass(slots=True)
class TravelAdvisory:
    """Travel advisory from Auswärtiges Amt or the UK FCDO."""

    level: str
    title: str | None
    country_name: str | None
    summary: str | None
    last_changes: str | None
    last_modified: datetime | None
    url: str | None


@dataclass(slots=True)
class Earthquake:
    """A single seismic event."""

    magnitude: float
    place: str | None
    time: datetime | None
    distance_km: float | None
    url: str | None
    event_id: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    depth_km: float | None = None


@dataclass(slots=True)
class EarthquakeInfo:
    """Recent seismic events around the current location."""

    count: int
    strongest: Earthquake | None
    events: list[Earthquake]


@dataclass(slots=True)
class NaturalEvent:
    """A storm, flood, volcano, wildfire or drought reported by GDACS."""

    event_id: str
    category: str
    name: str
    alert_level: str
    latitude: float
    longitude: float
    # Only known in relation to the traveller.
    distance_km: float | None
    severity: str | None
    started: datetime | None
    updated: datetime | None
    url: str | None


@dataclass(slots=True)
class KpForecast:
    """Kp index of one three hour block."""

    start: datetime
    kp_index: float
    status: str


@dataclass(slots=True)
class AuroraActivity:
    """What NOAA reports, before the local sky is taken into account."""

    kp_index: float
    observed_at: datetime | None
    # OVATION model: longitude, latitude and probability in percent of all cells
    # with any aurora, or None without a usable model run.
    nowcast: list[tuple[float, float, float]] | None = None
    nowcast_at: datetime | None = None
    kp_forecast: list[KpForecast] = field(default_factory=list)


@dataclass(slots=True)
class AuroraNight:
    """Best chance to see the aurora during one night."""

    day: date
    chance: str
    limited_by: str | None = None
    best_time: datetime | None = None
    kp_index: float | None = None
    cloud_cover: float | None = None
    dark_from: datetime | None = None
    dark_until: datetime | None = None


@dataclass(slots=True)
class AuroraInfo:
    """Chance to see the aurora from the current location."""

    activity: AuroraActivity
    # Chance right now, and the same without daylight and clouds.
    chance: str
    activity_level: str
    limited_by: str | None
    probability: float | None
    geomagnetic_latitude: float
    min_latitude: float | None
    is_dark: bool
    cloud_cover: float | None
    nights: list[AuroraNight]


@dataclass(slots=True)
class VacationModeData:
    """Everything the coordinator hands to the entities."""

    latitude: float | None = None
    longitude: float | None = None
    distance_home: float | None = None
    trip_start: datetime | None = None
    place: Place | None = None
    country: CountryInfo | None = None
    weather: WeatherData | None = None
    # Timezone of the destination, resolved once per update so the entities
    # never have to load it from disk inside the event loop.
    destination_tz: tzinfo | None = None
    air_quality: dict[str, float | None] | None = None
    marine: MarineData | None = None
    holidays: HolidayInfo | None = None
    currency: CurrencyInfo | None = None
    advisory: TravelAdvisory | None = None
    earthquakes: EarthquakeInfo | None = None
    natural_events: list[NaturalEvent] | None = None
    aurora: AuroraInfo | None = None
    errors: dict[str, str] = field(default_factory=dict)
