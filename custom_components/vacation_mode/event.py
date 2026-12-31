"""Event platform: ready-made triggers for warnings and border crossings."""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Callable
from copy import deepcopy
from datetime import datetime
from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .changes import Change, ChangeDetector, change_store
from .const import (
    EVENT_COUNTRY_CHANGED,
    MODULE_EARTHQUAKES,
    MODULE_NATURAL_EVENTS,
    MODULE_TRAVEL_ADVICE,
    WARNING_EVENT_TYPES,
)
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .entity import VacationModeEntity
from .models import VacationModeData

# Several changes in one update are fired one after the other. The state of an
# event entity is a timestamp, and equal states would not trigger automations.
_SPACING_SECONDS = 2

WARNING_MODULES = (MODULE_TRAVEL_ADVICE, MODULE_EARTHQUAKES, MODULE_NATURAL_EVENTS)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VacationModeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the event entities on top of the persisted situation."""
    coordinator = entry.runtime_data
    store = change_store(hass, entry.entry_id)
    detector = ChangeDetector(await store.async_load())

    entities: list[VacationModeEvent] = [
        VacationModeCountryEvent(coordinator, detector, store)
    ]
    if any(coordinator.modules.get(module) for module in WARNING_MODULES):
        entities.append(VacationModeWarningEvent(coordinator, detector, store))
    async_add_entities(entities)


class VacationModeEvent(VacationModeEntity, EventEntity):
    """Fires for every change the detector reports."""

    def __init__(
        self,
        coordinator: VacationModeCoordinator,
        key: str,
        detector: ChangeDetector,
        store: Store[dict[str, Any]],
    ) -> None:
        """Initialise the event entity."""
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._detector = detector
        self._store = store
        self._seen: VacationModeData | None = None
        self._started = False

    @abstractmethod
    def _detect(self) -> list[Change]:
        """Compare the latest data with the last known situation."""

    async def async_added_to_hass(self) -> None:
        """Catch up on a downtime as soon as automations are listening."""
        await super().async_added_to_hass()
        self.async_on_remove(async_at_started(self.hass, self._catch_up))

    @callback
    def _catch_up(self, _hass: HomeAssistant) -> None:
        """Publish the restored state first, so that a new event is a change."""
        self._started = True
        self.async_write_ha_state()
        self._fire_changes()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire new events, then publish the availability."""
        self._fire_changes()
        super()._handle_coordinator_update()

    @callback
    def _fire_changes(self) -> None:
        """Fire one event per change and remember the new situation."""
        if not self._started or self.coordinator.data is self._seen:
            # Too early, or only the position moved a little without any
            # source being queried.
            return
        self._seen = self.coordinator.data
        for index, change in enumerate(self._detect()):
            if index == 0:
                self._fire(change)
                continue
            self.async_on_remove(
                async_call_later(
                    self.hass, index * _SPACING_SECONDS, self._fire_later(change)
                )
            )
        self.coordinator.config_entry.async_create_task(
            self.hass, self._store.async_save(deepcopy(self._detector.state))
        )

    @callback
    def _fire(self, change: Change) -> None:
        """Fire a single event."""
        self._trigger_event(change.event_type, change.attributes)
        self.async_write_ha_state()

    def _fire_later(self, change: Change) -> Callable[[datetime], None]:
        """Return the callback that fires an event which had to queue up."""

        @callback
        def _fire(_now: datetime) -> None:
            self._fire(change)

        return _fire


class VacationModeCountryEvent(VacationModeEvent):
    """Fires when the traveller enters another country."""

    _attr_event_types = [EVENT_COUNTRY_CHANGED]

    def __init__(
        self,
        coordinator: VacationModeCoordinator,
        detector: ChangeDetector,
        store: Store[dict[str, Any]],
    ) -> None:
        """Initialise the country event."""
        super().__init__(coordinator, "country_changed", detector, store)

    def _detect(self) -> list[Change]:
        """Look for a border crossing."""
        return self._detector.country(self.coordinator.data)


class VacationModeWarningEvent(VacationModeEvent):
    """Fires on a new travel advisory, earthquake or natural event."""

    _attr_event_types = list(WARNING_EVENT_TYPES)

    def __init__(
        self,
        coordinator: VacationModeCoordinator,
        detector: ChangeDetector,
        store: Store[dict[str, Any]],
    ) -> None:
        """Initialise the warning event."""
        super().__init__(coordinator, "new_warning", detector, store)

    def _detect(self) -> list[Change]:
        """Look for warnings that are new or got stricter."""
        return self._detector.warnings(
            self.coordinator.data, self.coordinator.advisory_source, dt_util.utcnow()
        )
