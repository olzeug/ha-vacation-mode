"""Map markers for earthquakes and other natural events."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.location import distance as location_distance
from homeassistant.util.unit_conversion import DistanceConverter
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from .const import (
    CATEGORY_CYCLONE,
    CATEGORY_DROUGHT,
    CATEGORY_EARTHQUAKE,
    CATEGORY_FLOOD,
    CATEGORY_VOLCANO,
    CATEGORY_WILDFIRE,
    MARKER_SOURCE,
    MAX_MARKERS,
    MODULE_EARTHQUAKES,
    MODULE_NATURAL_EVENTS,
)
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .models import VacationModeData

ICONS = {
    CATEGORY_EARTHQUAKE: "mdi:pulse",
    CATEGORY_CYCLONE: "mdi:weather-hurricane",
    CATEGORY_FLOOD: "mdi:home-flood",
    CATEGORY_VOLCANO: "mdi:volcano",
    CATEGORY_WILDFIRE: "mdi:fire",
    CATEGORY_DROUGHT: "mdi:water-off",
}

ATTRIBUTION_USGS = "Data provided by the U.S. Geological Survey"
ATTRIBUTION_GDACS = "Data provided by GDACS"


@dataclass(slots=True)
class _Marker:
    """Everything the map needs to know about one event."""

    key: str
    category: str
    name: str
    latitude: float
    longitude: float
    attribution: str
    attributes: dict[str, Any] = field(default_factory=dict)


def _markers(data: VacationModeData) -> Iterator[_Marker]:
    """Turn the events around the traveller into markers, strongest first."""
    if data.earthquakes is not None:
        for quake in data.earthquakes.events[:MAX_MARKERS]:
            if (
                quake.event_id is None
                or quake.latitude is None
                or quake.longitude is None
            ):
                continue
            yield _Marker(
                key=f"{CATEGORY_EARTHQUAKE}_{quake.event_id}",
                category=CATEGORY_EARTHQUAKE,
                name=f"M {quake.magnitude:.1f} - {quake.place or 'Earthquake'}",
                latitude=quake.latitude,
                longitude=quake.longitude,
                attribution=ATTRIBUTION_USGS,
                attributes={
                    "magnitude": quake.magnitude,
                    "depth_km": quake.depth_km,
                    "time": quake.time.isoformat() if quake.time else None,
                    "url": quake.url,
                },
            )
    for event in (data.natural_events or ())[:MAX_MARKERS]:
        yield _Marker(
            key=f"{event.category}_{event.event_id}",
            category=event.category,
            name=event.name,
            latitude=event.latitude,
            longitude=event.longitude,
            attribution=ATTRIBUTION_GDACS,
            attributes={
                "alert_level": event.alert_level,
                "severity": event.severity,
                "time": event.started.isoformat() if event.started else None,
                "updated": event.updated.isoformat() if event.updated else None,
                "url": event.url,
            },
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VacationModeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep one marker per event in sync with the coordinator."""
    coordinator = entry.runtime_data
    modules = coordinator.modules
    if not modules.get(MODULE_EARTHQUAKES) and not modules.get(MODULE_NATURAL_EVENTS):
        return

    active: dict[str, VacationModeMarker] = {}

    @callback
    def _sync() -> None:
        """Add new events, update known ones and remove those that are over."""
        current = {marker.key: marker for marker in _markers(coordinator.data)}
        for key in active.keys() - current.keys():
            hass.async_create_task(active.pop(key).async_remove(force_remove=True))
        added = []
        for key, marker in current.items():
            if (entity := active.get(key)) is not None:
                entity.async_update_marker(marker)
            else:
                active[key] = VacationModeMarker(coordinator, marker)
                added.append(active[key])
        if added:
            async_add_entities(added)

    _sync()
    entry.async_on_unload(coordinator.async_add_listener(_sync))


class VacationModeMarker(GeolocationEvent):
    """One event on the map; its state is the distance to the traveller.

    Events come and go, so they deliberately have no unique ID: the entity
    registry would otherwise collect every earthquake forever.
    """

    _attr_should_poll = False
    _attr_source = MARKER_SOURCE

    def __init__(self, coordinator: VacationModeCoordinator, marker: _Marker) -> None:
        """Initialise the marker."""
        self._coordinator = coordinator
        self._apply(marker)

    @callback
    def _apply(self, marker: _Marker) -> None:
        """Copy the event into the entity attributes."""
        self._marker = marker
        self._attr_name = marker.name
        self._attr_icon = ICONS.get(marker.category, "mdi:alert")
        self._attr_latitude = marker.latitude
        self._attr_longitude = marker.longitude
        self._attr_attribution = marker.attribution

    @callback
    def async_update_marker(self, marker: _Marker) -> None:
        """Take over revised details and the traveller's new position."""
        self._apply(marker)
        # The entity may still be on its way into Home Assistant.
        if self.hass is not None and self.entity_id is not None:
            self.async_write_ha_state()

    @property
    def unit_of_measurement(self) -> str:
        """Return the unit of the distance."""
        if self.hass.config.units is US_CUSTOMARY_SYSTEM:
            return UnitOfLength.MILES
        return UnitOfLength.KILOMETERS

    @property
    def distance(self) -> float | None:
        """Return the distance between the traveller and the event."""
        data = self._coordinator.data
        if data.latitude is None or data.longitude is None:
            return None
        metres = location_distance(
            data.latitude, data.longitude, self._marker.latitude, self._marker.longitude
        )
        if metres is None:
            return None
        return DistanceConverter.convert(
            metres, UnitOfLength.METERS, self.unit_of_measurement
        )

    @property
    def extra_state_attributes(self) -> Mapping[str, Any]:
        """Return the details of the event."""
        return {
            "category": self._marker.category,
            "tracked_entity": self._coordinator.person_entity_id,
            **self._marker.attributes,
        }
