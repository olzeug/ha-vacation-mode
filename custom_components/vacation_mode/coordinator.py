"""Data update coordinator for Vacation Mode."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, tzinfo
import logging
from typing import Any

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
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance as location_distance

from . import api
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
    LOCATION_CHANGE_THRESHOLD_M,
    MODULE_AIR_QUALITY,
    MODULE_AURORA,
    MODULE_COUNTRY_INFO,
    MODULE_CURRENCY,
    MODULE_EARTHQUAKES,
    MODULE_HOLIDAYS,
    MODULE_MARINE,
    MODULE_TRAVEL_ADVICE,
    MODULE_WEATHER,
    TTL_AURORA,
    TTL_CURRENCY,
    TTL_GEOCODE,
    TTL_HOLIDAYS,
    TTL_TRAVEL_ADVICE,
)
from .country_data import async_get_country_info
from .models import Place, VacationModeData

_LOGGER = logging.getLogger(__name__)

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
        self._session = async_get_clientsession(hass)
        self._cache: dict[str, _CacheEntry] = {}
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

    # -- update -------------------------------------------------------------

    async def async_force_refresh(self) -> None:
        """Refetch every source, ignoring the cached results and their TTLs."""
        _LOGGER.debug("Forced refresh, dropping %d cached results", len(self._cache))
        self._cache.clear()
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
        if modules.get(MODULE_AURORA):
            tasks["aurora"] = self._async_source(
                "aurora",
                lambda: api.async_get_aurora(self._session, latitude),
                errors,
                cache_key=f"{latitude:.1f}",
                ttl=TTL_AURORA,
                fallback=(self.data.aurora if keep_previous and self.data else None),
            )
        if modules.get(MODULE_CURRENCY) and data.country and data.country.currency:
            base = self._option(CONF_HOME_CURRENCY, DEFAULT_HOME_CURRENCY)
            target = data.country.currency
            tasks["currency"] = self._async_source(
                "currency",
                lambda: api.async_get_exchange_rate(self._session, base, target),
                errors,
                cache_key=f"{base}-{target}",
                ttl=TTL_CURRENCY,
            )
        if modules.get(MODULE_TRAVEL_ADVICE) and country_code:
            iso3 = data.country.iso3 if data.country else None
            advisory_source = self._option(
                CONF_TRAVEL_ADVICE_SOURCE, DEFAULT_TRAVEL_ADVICE_SOURCE
            )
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
            results = await asyncio.gather(*tasks.values())
            for name, result in zip(tasks, results, strict=True):
                setattr(data, name, result)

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
