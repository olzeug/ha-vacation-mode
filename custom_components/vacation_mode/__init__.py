"""The Vacation Mode integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .changes import change_store
from .const import DOMAIN
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .frontend import async_register_frontend
from .services import async_setup_services

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.GEO_LOCATION,
    Platform.SENSOR,
    Platform.WEATHER,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions and frontend cards, independent of entries."""
    async_setup_services(hass)
    await async_register_frontend(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: VacationModeConfigEntry
) -> bool:
    """Set up Vacation Mode from a config entry."""
    coordinator = VacationModeCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: VacationModeConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant, entry: VacationModeConfigEntry
) -> None:
    """Delete the remembered situation together with the entry."""
    await change_store(hass, entry.entry_id).async_remove()


async def async_reload_entry(
    hass: HomeAssistant, entry: VacationModeConfigEntry
) -> None:
    """Reload the entry after its options changed."""
    await hass.config_entries.async_reload(entry.entry_id)
