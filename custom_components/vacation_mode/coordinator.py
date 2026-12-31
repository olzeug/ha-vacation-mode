"""Data update coordinator for Vacation Mode."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone, tzinfo
import logging
from typing import Any

from aiohttp import DummyCookieJar
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_LATITUDE,
    ATTR_LONGITUDE,
    STATE_HOME,
    STATE_NOT_HOME,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance as location_distance

from . import api, aurora
from .api import VacationModeApiError
from .const import (
    CONF_HOME_CURRENCY,
    CONF_MODULES,
    CONF_PERSON_ENTITY,
    CONF_TRAVEL_ADVICE_SOURCE,
    COORD_PRECISION_GEOCODE,
    DEFAULT_HOME_CURRENCY,
    DEFAULT_MODULES,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TRAVEL_ADVICE_SOURCE,
    DOMAIN,
    HOLIDAY_YEARS_AROUND,
    LOCATION_CHANGE_THRESHOLD_M,
    MODULE_AIR_QUALITY,
    MODULE_AURORA,
    MODULE_COUNTRY_INFO,
    MODULE_CURRENCY,
    MODULE_EARTHQUAKES,
    MODULE_HOLIDAYS,
    MODULE_MARINE,
    MODULE_NATURAL_EVENTS,
    MODULE_TRAVEL_ADVICE,
    MODULE_WEATHER,
    TTL_AURORA,
    TTL_CURRENCY,
    TTL_GEOCODE,
    TTL_HOLIDAYS,
    TTL_HOLIDAYS_MISSING,
    TTL_NATURAL_EVENTS,
    TTL_TRAVEL_ADVICE,
)
from .country_data import async_get_country_info
from .geomagnetic import async_get_geomagnetic_grid
from .models import (
    AuroraActivity,
    AuroraInfo,
    CurrencyInfo,
    ExchangeRates,
    Holiday,
    Place,
    VacationModeData,
)

_LOGGER = logging.getLogger(__name__)

# Cache key of documents that are the same wherever the traveller is.
_WORLDWIDE = "worldwide"

type VacationModeConfigEntry = ConfigEntry[VacationModeCoordinator]


@dataclass(slots=True)
class _CacheEntry:
    """A cached source result together with its invalidation key."""

    key: str
    expires: datetime
    value: Any


class VacationModeCoordinator(DataUpdateCoordinator[VacationModeData]):
    """Polls all configured data sources for the tracked person's location."""

    config_entry: VacationModeConfigEntry

    def __init__(
        self, hass: HomeAssistant, config_entry: VacationModeConfigEntry
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=config_entry,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        # Some sources set cookies, which would make the requests recognisable.
        self._session = async_create_clientsession(hass, cookie_jar=DummyCookieJar())
        self._cache: dict[str, _CacheEntry] = {}
        self._holiday_years: dict[tuple[str, str | None, int], _CacheEntry] = {}
        self._geocoded_at: tuple[float, float] | None = None
        self._last_location: tuple[float, float] | None = None
        self._trip_start: datetime | None = None
        self._failing_sources: set[str] = set()
        self._user_agent: str = api.DEFAULT_USER_AGENT

    @property
    def person_entity_id(self) -> str:
        """Entity ID of the tracked person."""
        return self.config_entry.data[CONF_PERSON_ENTITY]

    @property
    def modules(self) -> dict[str, bool]:
        """Enabled modules."""
        return {
            **DEFAULT_MODULES,
            **self.config_entry.options.get(CONF_MODULES, {}),
        }

    @property
    def advisory_source(self) -> str:
        """Selected provider of the travel advisories."""
        return self._option(CONF_TRAVEL_ADVICE_SOURCE, DEFAULT_TRAVEL_ADVICE_SOURCE)

    @property
    def home_currency(self) -> str:
        """Currency the exchange rates are based on."""
        return self._option(CONF_HOME_CURRENCY, DEFAULT_HOME_CURRENCY)

    def _option(self, key: str, default: Any) -> Any:
        """Read an option with a fallback to the initial config data."""
        return self.config_entry.options.get(
            key, self.config_entry.data.get(key, default)
        )

    async def _async_setup(self) -> None:
        """Load integration metadata and register state listeners."""
        integration = await async_get_integration(self.hass, DOMAIN)
        self._user_agent = (
            f"ha-vacation-mode/{integration.version} "
            "(+https://github.com/olzeug/ha-vacation-mode)"
        )
        self.config_entry.async_on_unload(
            async_track_state_change_event(
                self.hass, [self.person_entity_id], self._handle_person_change
            )
        )

    # -- location helpers ---------------------------------------------------

    def _coordinates(self, state: State | None) -> tuple[float, float] | None:
        """Read latitude/longitude attributes from a state."""
        if state is None:
            return None
        latitude = state.attributes.get(ATTR_LATITUDE)
        longitude = state.attributes.get(ATTR_LONGITUDE)
        if latitude is None or longitude is None:
            return None
        return float(latitude), float(longitude)

    def _zone_location(self, state: State) -> tuple[float, float] | None:
        """Resolve coordinates from the person's active zone."""
        if state.state == STATE_HOME:
            return self._home_location()

        for zone_entity_id in state.attributes.get("in_zones") or ():
            if (
                coords := self._coordinates(self.hass.states.get(zone_entity_id))
            ) is not None:
                return coords

        if state.state != STATE_NOT_HOME:
            for zone_state in self.hass.states.async_all("zone"):
                if (
                    zone_state.name == state.state
                    and (coords := self._coordinates(zone_state)) is not None
                ):
                    return coords

        return None

    def _current_location(self) -> tuple[float, float] | None:
        """Read the coordinates of the tracked person, falling back to their zone."""
        state = self.hass.states.get(self.person_entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        if (coords := self._coordinates(state)) is not None:
            return coords
        return self._zone_location(state)

    def _home_location(self) -> tuple[float, float] | None:
        """Read the coordinates of zone.home, falling back to the HA config."""
        if (coords := self._coordinates(self.hass.states.get("zone.home"))) is not None:
            return coords
        config = self.hass.config
        if config.latitude is None or config.longitude is None:
            return None
        return config.latitude, config.longitude

    def _distance_home(self, latitude: float, longitude: float) -> float | None:
        """Distance between the person and home in kilometres."""
        if (home := self._home_location()) is None:
            return None
        metres = location_distance(latitude, longitude, home[0], home[1])
        return round(metres / 1000, 2) if metres is not None else None

    def _update_trip_start(self) -> datetime | None:
        """Track when the person last left home."""
        state = self.hass.states.get(self.person_entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return self._trip_start
        if state.state == STATE_HOME:
            self._trip_start = None
            return None
        if self._trip_start is None:
            self._trip_start = state.last_changed or dt_util.utcnow()
        return self._trip_start

    def restore_trip_start(self, trip_start: datetime) -> None:
        """Restore a persisted trip start timestamp if the person is still away."""
        state = self.hass.states.get(self.person_entity_id)
        if state is not None and state.state == STATE_HOME:
            return
        if self._trip_start is None or trip_start < self._trip_start:
            self._trip_start = trip_start
            if self.data is not None:
                self.data.trip_start = trip_start

    @callback
    def _handle_person_change(self, event: Event[EventStateChangedData]) -> None:
        """React to movement of the tracked person."""
        if (location := self._current_location()) is None:
            return
        if self._last_location is None:
            self.hass.async_create_task(self.async_request_refresh())
            return

        moved = location_distance(*location, *self._last_location)
        if moved is not None and moved > LOCATION_CHANGE_THRESHOLD_M:
            _LOGGER.debug("Person moved %.0f m, refreshing", moved)
            self.hass.async_create_task(self.async_request_refresh())
            return

        # Small movements only update the cheap, locally computed values.
        if self.data is not None:
            self.data.latitude, self.data.longitude = location
            self.data.distance_home = self._distance_home(*location)
            self.data.trip_start = self._update_trip_start()
            self.async_update_listeners()

    # -- source helpers -----------------------------------------------------

    async def _async_source[T](
        self,
        name: str,
        factory: Callable[[], Coroutine[Any, Any, T]],
        errors: dict[str, str],
        *,
        cache_key: str | None = None,
        ttl: timedelta | None = None,
        fallback: T | None = None,
    ) -> T | None:
        """Run one source, keeping failures local to that source."""
        now = dt_util.utcnow()
        cached = self._cache.get(name)
        if (
            ttl is not None
            and cached is not None
            and cached.key == cache_key
            and cached.expires > now
        ):
            return cached.value

        try:
            value = await factory()
        except VacationModeApiError as err:
            errors[name] = str(err)
            reusing_cache = cached is not None and cached.key == cache_key
            if name not in self._failing_sources:
                self._failing_sources.add(name)
                if reusing_cache:
                    _LOGGER.warning(
                        "Source %s failed, reusing cached data: %s", name, err
                    )
                else:
                    _LOGGER.warning("Source %s failed: %s", name, err)
            else:
                _LOGGER.debug("Source %s still failing: %s", name, err)
            if reusing_cache:
                return cached.value
            return fallback
        except Exception as err:  # noqa: BLE001 - never break other sources
            self._failing_sources.add(name)
            _LOGGER.exception("Unexpected error in source %s", name)
            errors[name] = str(err)
            return fallback

        if name in self._failing_sources:
            self._failing_sources.discard(name)
            _LOGGER.info("Source %s recovered", name)
        if ttl is not None and cache_key is not None:
            self._cache[name] = _CacheEntry(cache_key, now + ttl, value)
        return value

    def _is_near_last_location(self, latitude: float, longitude: float) -> bool:
        """Return whether coordinates are still within the movement threshold."""
        if self._last_location is None:
            return False
        moved = location_distance(latitude, longitude, *self._last_location)
        return moved is not None and moved <= LOCATION_CHANGE_THRESHOLD_M

    async def _async_place(
        self, latitude: float, longitude: float, errors: dict[str, str]
    ) -> Place | None:
        """Reverse geocode, but only after a relevant location change."""
        previous = self.data.place if self.data else None
        if previous is not None and self._geocoded_at is not None:
            moved = location_distance(latitude, longitude, *self._geocoded_at)
            cached = self._cache.get("geocode")
            fresh = cached is not None and cached.expires > dt_util.utcnow()
            if moved is not None and moved <= LOCATION_CHANGE_THRESHOLD_M and fresh:
                return previous

        fallback = (
            previous if self._is_near_last_location(latitude, longitude) else None
        )
        place = await self._async_source(
            "geocode",
            lambda: api.async_reverse_geocode(
                self._session,
                latitude,
                longitude,
                self.hass.config.language,
                user_agent=self._user_agent,
            ),
            errors,
            cache_key=(
                f"{latitude:.{COORD_PRECISION_GEOCODE}f},"
                f"{longitude:.{COORD_PRECISION_GEOCODE}f}"
            ),
            ttl=TTL_GEOCODE,
            fallback=fallback,
        )
        if place is not None and "geocode" not in errors:
            self._geocoded_at = (latitude, longitude)
        return place

    async def _async_destination_tz(self, data: VacationModeData) -> tzinfo | None:
        """Resolve the timezone of the destination reported by the forecast."""
        if data.weather is None:
            return None
        if data.weather.timezone and (
            resolved := await dt_util.async_get_time_zone(data.weather.timezone)
        ):
            return resolved
        # Unknown timezone name: a fixed offset still gives the correct clock.
        return timezone(timedelta(seconds=data.weather.utc_offset_seconds))

    async def _async_aurora(
        self, activity: AuroraActivity | None, data: VacationModeData
    ) -> AuroraInfo | None:
        """Combine the global activity with the sky at the destination."""
        if activity is None or data.latitude is None or data.longitude is None:
            return None
        # Thousands of grid cells and sun positions, too much for the event loop.
        return await self.hass.async_add_executor_job(
            aurora.estimate,
            activity,
            data.latitude,
            data.longitude,
            await async_get_geomagnetic_grid(self.hass),
            data.weather,
            dt_util.utcnow(),
        )

    # -- on demand data -----------------------------------------------------

    async def async_exchange_rates(self) -> ExchangeRates:
        """Return all rates of the home currency, fetching them when outdated.

        One response covers every currency, so conversions and a change of
        country need no further requests.
        """
        base = self.home_currency
        now = dt_util.utcnow()
        cached = self._cache.get("exchange_rates")
        if cached is not None and cached.key == base and cached.expires > now:
            return cached.value
        rates = await api.async_get_exchange_rates(self._session, base)
        self._cache["exchange_rates"] = _CacheEntry(base, now + TTL_CURRENCY, rates)
        return rates

    async def _async_currency(self, target: str) -> CurrencyInfo:
        """Return the rate between the home and the local currency."""
        base = self.home_currency
        if base == target:
            return CurrencyInfo(base=base, target=target, rate=1.0, day=None)
        rates = await self.async_exchange_rates()
        if target not in rates.rates:
            raise VacationModeApiError(f"No exchange rate for {base}/{target}")
        return CurrencyInfo(
            base=base, target=target, rate=rates.rates[target], day=rates.day
        )

    async def async_holidays_between(self, start: date, end: date) -> list[Holiday]:
        """Return the holidays of a period, fetching years not yet loaded."""
        info = self.data.holidays if self.data else None
        if info is None:
            return []
        place = self.data.place
        region = place.region_code if place else None

        this_year = dt_util.now().year
        known = {holiday.day.year for holiday in info.holidays}
        holidays = list(info.holidays)
        for year in range(
            max(start.year, this_year - HOLIDAY_YEARS_AROUND),
            min(end.year, this_year + HOLIDAY_YEARS_AROUND) + 1,
        ):
            if year in known:
                continue
            holidays += await self._async_holiday_year(info.country_code, region, year)
        return sorted(
            (holiday for holiday in holidays if start <= holiday.day <= end),
            key=lambda holiday: holiday.day,
        )

    async def _async_holiday_year(
        self, country_code: str, region: str | None, year: int
    ) -> list[Holiday]:
        """Return the holidays of one year from the cache or the API.

        Failures are remembered for a while too: the calendar asks again every
        few minutes, and a year that is not published yet stays that way.
        """
        key = (country_code, region, year)
        now = dt_util.utcnow()
        cached = self._holiday_years.get(key)
        if cached is not None and cached.expires > now:
            return cached.value
        holidays: list[Holiday] = []
        ttl = TTL_HOLIDAYS
        try:
            holidays = await api.async_get_holidays_of_year(
                self._session, country_code, year, region
            )
        except VacationModeApiError as err:
            _LOGGER.debug("No holidays for %s: %s", key, err)
            ttl = TTL_HOLIDAYS_MISSING
        self._holiday_years[key] = _CacheEntry(str(year), now + ttl, holidays)
        return holidays

    # -- update -------------------------------------------------------------

    async def async_force_refresh(self) -> None:
        """Refetch every source, ignoring the cached results and their TTLs."""
        _LOGGER.debug("Forced refresh, dropping %d cached results", len(self._cache))
        self._cache.clear()
        self._holiday_years.clear()
        self._geocoded_at = None
        await self.async_refresh()

    async def _async_update_data(self) -> VacationModeData:
        """Fetch every enabled source for the current location."""
        location = self._current_location() or self._last_location
        if location is None:
            _LOGGER.warning(
                "No coordinates available yet for %s; entities will be "
                "unavailable until a location is reported",
                self.person_entity_id,
            )
            return VacationModeData()

        latitude, longitude = location
        errors: dict[str, str] = {}
        data = VacationModeData(
            latitude=latitude,
            longitude=longitude,
            distance_home=self._distance_home(latitude, longitude),
            trip_start=self._update_trip_start(),
        )

        modules = self.modules
        keep_previous = self.data is not None and self._is_near_last_location(
            latitude, longitude
        )
        data.place = await self._async_place(latitude, longitude, errors)
        country_code = data.place.country_code if data.place else None
        if country_code:
            data.country = await async_get_country_info(self.hass, country_code)

        tasks: dict[str, Coroutine[Any, Any, Any]] = {}

        if modules.get(MODULE_WEATHER):
            tasks["weather"] = self._async_source(
                "weather",
                lambda: api.async_get_forecast(self._session, latitude, longitude),
                errors,
                fallback=self.data.weather if keep_previous and self.data else None,
            )
        if modules.get(MODULE_AIR_QUALITY):
            tasks["air_quality"] = self._async_source(
                "air_quality",
                lambda: api.async_get_air_quality(self._session, latitude, longitude),
                errors,
                fallback=(
                    self.data.air_quality if keep_previous and self.data else None
                ),
            )
        if modules.get(MODULE_MARINE):
            tasks["marine"] = self._async_source(
                "marine",
                lambda: api.async_get_marine(self._session, latitude, longitude),
                errors,
                fallback=(self.data.marine if keep_previous and self.data else None),
            )
        if modules.get(MODULE_EARTHQUAKES):
            tasks["earthquakes"] = self._async_source(
                "earthquakes",
                lambda: api.async_get_earthquakes(self._session, latitude, longitude),
                errors,
                fallback=(
                    self.data.earthquakes if keep_previous and self.data else None
                ),
            )
        if modules.get(MODULE_NATURAL_EVENTS):
            tasks["natural_events"] = self._async_source(
                "natural_events",
                lambda: api.async_get_natural_events(self._session),
                errors,
                cache_key=_WORLDWIDE,
                ttl=TTL_NATURAL_EVENTS,
                fallback=(
                    self.data.natural_events if keep_previous and self.data else None
                ),
            )
        if modules.get(MODULE_AURORA):
            tasks["aurora"] = self._async_source(
                "aurora",
                lambda: api.async_get_aurora(self._session),
                errors,
                cache_key=_WORLDWIDE,
                ttl=TTL_AURORA,
                fallback=(
                    self.data.aurora.activity
                    if self.data and self.data.aurora
                    else None
                ),
            )
        if modules.get(MODULE_CURRENCY) and data.country and data.country.currency:
            target = data.country.currency
            tasks["currency"] = self._async_source(
                "currency",
                lambda: self._async_currency(target),
                errors,
                cache_key=f"{self.home_currency}-{target}",
                ttl=TTL_CURRENCY,
            )
        if modules.get(MODULE_TRAVEL_ADVICE) and country_code:
            iso3 = data.country.iso3 if data.country else None
            advisory_source = self.advisory_source
            country_name = (
                data.country.name_en
                if data.country
                else (data.place.country if data.place else None)
            )
            tasks["advisory"] = self._async_source(
                "advisory",
                lambda: api.async_get_travel_advice(
                    self._session,
                    country_code,
                    iso3,
                    source=advisory_source,
                    country_name=country_name,
                ),
                errors,
                cache_key=f"{advisory_source}:{country_code}",
                ttl=TTL_TRAVEL_ADVICE,
            )

        if tasks:
            results = dict(
                zip(tasks, await asyncio.gather(*tasks.values()), strict=True)
            )
            activity = results.pop("aurora", None)
            events = results.pop("natural_events", None)
            for name, result in results.items():
                setattr(data, name, result)
            # The worldwide lists stay cached while travelling, only the part
            # that depends on the position is worked out again.
            if events is not None:
                data.natural_events = api.natural_events_nearby(
                    events, latitude, longitude
                )
            # Needs the clouds, hence only after the forecast has arrived.
            data.aurora = await self._async_aurora(activity, data)

        data.destination_tz = await self._async_destination_tz(data)

        if modules.get(MODULE_HOLIDAYS) and country_code:
            region_code = data.place.region_code if data.place else None
            today = (
                dt_util.utcnow().astimezone(data.destination_tz).date()
                if data.destination_tz is not None
                else dt_util.now().date()
            )
            data.holidays = await self._async_source(
                "holidays",
                lambda: api.async_get_holidays(
                    self._session,
                    country_code,
                    today,
                    region_code=region_code,
                ),
                errors,
                cache_key=f"{country_code}-{region_code or ''}-{today}",
                ttl=TTL_HOLIDAYS,
            )

        if not modules.get(MODULE_COUNTRY_INFO):
            data.country = None
        data.errors = errors
        self._last_location = location

        if errors:
            _LOGGER.debug("Update finished with failed sources: %s", list(errors))
        return data
