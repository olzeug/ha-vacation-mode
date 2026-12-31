"""Actions exposed by the Vacation Mode integration."""

from __future__ import annotations

import asyncio
from datetime import datetime
import logging

from homeassistant.const import ATTR_AREA_ID, ATTR_DEVICE_ID, ATTR_ENTITY_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .api import VacationModeApiError
from .aurora import KP_INTERVAL
from .const import (
    DOMAIN,
    MODULE_AURORA,
    MODULE_CURRENCY,
    MODULE_MARINE,
    SERVICE_CONVERT_CURRENCY,
    SERVICE_GET_AURORA_FORECAST,
    SERVICE_GET_COUNTRY_INFO,
    SERVICE_GET_TIDES,
    SERVICE_REFRESH,
)
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .country_data import async_get_country_info

_LOGGER = logging.getLogger(__name__)

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_AMOUNT = "amount"
ATTR_FROM_CURRENCY = "from_currency"
ATTR_TO_CURRENCY = "to_currency"
ATTR_COUNTRY_CODE = "country_code"

_CURRENCY_CODE = vol.All(cv.string, vol.Strip, vol.Upper, vol.Match(r"^[A-Z]{3}$"))
_COUNTRY_CODE = vol.All(cv.string, vol.Strip, vol.Upper, vol.Match(r"^[A-Z]{2}$"))

REFRESH_SCHEMA = vol.Schema(cv.TARGET_SERVICE_FIELDS)
ENTRY_SCHEMA = vol.Schema({vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string})
CONVERT_CURRENCY_SCHEMA = ENTRY_SCHEMA.extend(
    {
        vol.Required(ATTR_AMOUNT): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=1e15)
        ),
        vol.Optional(ATTR_FROM_CURRENCY): _CURRENCY_CODE,
        vol.Optional(ATTR_TO_CURRENCY): _CURRENCY_CODE,
    }
)
COUNTRY_INFO_SCHEMA = ENTRY_SCHEMA.extend(
    {vol.Optional(ATTR_COUNTRY_CODE): _COUNTRY_CODE}
)


def _targeted_entry_ids(hass: HomeAssistant, call: ServiceCall) -> set[str] | None:
    """Config entry ids the call points at, or None when it has no target."""
    devices = cv.ensure_list(call.data.get(ATTR_DEVICE_ID, []))
    entities = cv.ensure_list(call.data.get(ATTR_ENTITY_ID, []))
    areas = cv.ensure_list(call.data.get(ATTR_AREA_ID, []))
    if not devices and not entities and not areas:
        return None

    device_registry = dr.async_get(hass)
    entity_registry = er.async_get(hass)
    for area_id in areas:
        devices.extend(
            device.id for device in dr.async_entries_for_area(device_registry, area_id)
        )

    entry_ids: set[str] = set()
    for device_id in devices:
        if (device := device_registry.async_get(device_id)) is not None:
            if hasattr(device, "config_entry_id"):
                if device.config_entry_id is not None:
                    entry_ids.add(device.config_entry_id)
            else:
                entry_ids.update(device.config_entries)
    for entity_id in entities:
        entry = entity_registry.async_get(entity_id)
        if entry is not None and entry.config_entry_id is not None:
            entry_ids.add(entry.config_entry_id)
    return entry_ids


def _target_entries(
    hass: HomeAssistant, call: ServiceCall
) -> list[VacationModeConfigEntry]:
    """Resolve the loaded entries the call applies to."""
    loaded = hass.config_entries.async_loaded_entries(DOMAIN)
    if not loaded:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_loaded_entry"
        )

    if (entry_ids := _targeted_entry_ids(hass, call)) is None:
        return loaded

    entries = [entry for entry in loaded if entry.entry_id in entry_ids]
    if not entries:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_target_match"
        )
    return entries


async def _async_refresh(call: ServiceCall) -> None:
    """Refetch every source of the targeted entries, ignoring the caches."""
    entries = _target_entries(call.hass, call)
    _LOGGER.debug("Manual refresh of %d entries", len(entries))
    await asyncio.gather(
        *(entry.runtime_data.async_force_refresh() for entry in entries)
    )
    missing = [
        entry.runtime_data.person_entity_id
        for entry in entries
        if (data := entry.runtime_data.data) is None
        or data.latitude is None
        or data.longitude is None
    ]
    if missing:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="no_coordinates",
            translation_placeholders={"entities": ", ".join(missing)},
        )


def _coordinator(call: ServiceCall, module: str | None) -> VacationModeCoordinator:
    """Resolve the traveller an action with a response is about."""
    loaded = call.hass.config_entries.async_loaded_entries(DOMAIN)
    if not loaded:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_loaded_entry"
        )
    if (entry_id := call.data.get(ATTR_CONFIG_ENTRY_ID)) is not None:
        loaded = [entry for entry in loaded if entry.entry_id == entry_id]
        if not loaded:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_target_match"
            )
    elif len(loaded) > 1:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_required"
        )

    coordinator: VacationModeCoordinator = loaded[0].runtime_data
    if module is not None and not coordinator.modules.get(module):
        # A disabled module is never queried, not even on request.
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="module_disabled",
            translation_placeholders={"module": module},
        )
    return coordinator


async def _async_convert_currency(call: ServiceCall) -> ServiceResponse:
    """Convert an amount locally with the cached exchange rates."""
    coordinator = _coordinator(call, MODULE_CURRENCY)
    home = coordinator.home_currency
    target = call.data.get(ATTR_TO_CURRENCY, home)
    source = call.data.get(ATTR_FROM_CURRENCY)
    if source is None:
        if (local := coordinator.data.currency) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_local_currency"
            )
        source = local.target

    try:
        rates = await coordinator.async_exchange_rates()
    except VacationModeApiError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="source_failed",
            translation_placeholders={"error": str(err)},
        ) from err
    for currency in (source, target):
        if currency not in rates.rates:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_currency",
                translation_placeholders={"currency": currency},
            )

    amount: float = call.data[ATTR_AMOUNT]
    rate = rates.rates[target] / rates.rates[source]
    return {
        "amount": amount,
        "from_currency": source,
        "to_currency": target,
        "rate": round(rate, 6),
        "result": round(amount * rate, 2),
        "date": rates.day.isoformat() if rates.day else None,
    }


async def _async_get_tides(call: ServiceCall) -> ServiceResponse:
    """Return the coming high and low tides and the hourly sea level."""
    coordinator = _coordinator(call, MODULE_MARINE)
    marine = coordinator.data.marine
    tide = marine.tide if marine else None
    now = dt_util.utcnow()
    zone = coordinator.data.destination_tz or dt_util.get_default_time_zone()
    return {
        "tides": [
            {
                "type": extreme.kind,
                "time": extreme.time.astimezone(zone).isoformat(),
                "height": extreme.height,
            }
            for extreme in (tide.extremes if tide else ())
            if extreme.time > now
        ],
        "sea_level": [
            {"time": time.astimezone(zone).isoformat(), "height": level}
            for time, level in (tide.levels if tide else ())
            if time >= now
        ],
    }


async def _async_get_aurora_forecast(call: ServiceCall) -> ServiceResponse:
    """Return the chance of the coming nights and the Kp forecast behind it."""
    coordinator = _coordinator(call, MODULE_AURORA)
    aurora = coordinator.data.aurora
    now = dt_util.utcnow()
    zone = coordinator.data.destination_tz or dt_util.get_default_time_zone()

    def _format(moment: datetime | None) -> str | None:
        return moment.astimezone(zone).isoformat() if moment else None

    return {
        "geomagnetic_latitude": aurora.geomagnetic_latitude if aurora else None,
        "nights": [
            {
                "date": night.day.isoformat(),
                "chance": night.chance,
                "limited_by": night.limited_by,
                "best_time": _format(night.best_time),
                "kp_index": night.kp_index,
                "cloud_cover": night.cloud_cover,
                "dark_from": _format(night.dark_from),
                "dark_until": _format(night.dark_until),
            }
            for night in (aurora.nights if aurora else ())
        ],
        "kp_forecast": [
            {
                "time": _format(block.start),
                "kp_index": block.kp_index,
                "status": block.status,
            }
            for block in (aurora.activity.kp_forecast if aurora else ())
            if block.start + KP_INTERVAL > now
        ],
    }


async def _async_get_country_info(call: ServiceCall) -> ServiceResponse:
    """Return the bundled facts of any country without network access."""
    code = call.data.get(ATTR_COUNTRY_CODE)
    if code is None:
        place = _coordinator(call, None).data.place
        if place is None or not (code := place.country_code):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_current_country"
            )
    if (info := await async_get_country_info(call.hass, code)) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unknown_country",
            translation_placeholders={"country": code},
        )
    german = call.hass.config.language.startswith("de")
    return {
        "country_code": info.country_code,
        "name": info.name_de if german else info.name_en,
        "currency": info.currency,
        "calling_code": info.calling_code,
        "capital": info.capital,
        "languages": list(info.languages),
        "emergency": dict(info.emergency),
        "plugs": list(info.plugs),
        "voltage": info.voltage,
        "frequency": info.frequency,
        "tap_water": info.tap_water,
    }


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration wide actions."""
    hass.services.async_register(
        DOMAIN, SERVICE_REFRESH, _async_refresh, schema=REFRESH_SCHEMA
    )
    for service, handler, schema in (
        (SERVICE_CONVERT_CURRENCY, _async_convert_currency, CONVERT_CURRENCY_SCHEMA),
        (SERVICE_GET_TIDES, _async_get_tides, ENTRY_SCHEMA),
        (SERVICE_GET_AURORA_FORECAST, _async_get_aurora_forecast, ENTRY_SCHEMA),
        (SERVICE_GET_COUNTRY_INFO, _async_get_country_info, COUNTRY_INFO_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN,
            service,
            handler,
            schema=schema,
            supports_response=SupportsResponse.ONLY,
        )
