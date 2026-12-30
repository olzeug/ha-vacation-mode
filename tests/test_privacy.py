"""Tests for outbound coordinate precision (privacy data minimization)."""

from __future__ import annotations

import logging

import aiohttp
from aioresponses import aioresponses
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vacation_mode import api
from custom_components.vacation_mode.const import (
    COORD_PRECISION_AIR_QUALITY,
    COORD_PRECISION_EARTHQUAKES,
    COORD_PRECISION_GEOCODE,
    COORD_PRECISION_MARINE,
    COORD_PRECISION_WEATHER,
)

from . import payloads
from .conftest import PERSON_ENTITY, URLS, register_sources

PRECISE_LAT = 7.884231
PRECISE_LON = 98.392478


def _request_params(mocked: aioresponses, base_url: str) -> dict[str, object]:
    """Return query params for the recorded request matching base_url."""
    for (_method, url), calls in mocked.requests.items():
        if str(url).startswith(base_url) and calls:
            return dict(calls[0].kwargs.get("params") or {})
    raise AssertionError(f"No request recorded for {base_url}")


async def test_outbound_requests_round_coordinates(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """Each external API receives only the minimum coordinate precision it needs."""
    hass.states.async_set(
        PERSON_ENTITY,
        "not_home",
        {"latitude": PRECISE_LAT, "longitude": PRECISE_LON},
    )

    with aioresponses() as mocked:
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        weather_params = _request_params(mocked, api.FORECAST_URL)
        assert weather_params["latitude"] == round(PRECISE_LAT, COORD_PRECISION_WEATHER)
        assert weather_params["longitude"] == round(
            PRECISE_LON, COORD_PRECISION_WEATHER
        )

        air_params = _request_params(mocked, api.AIR_QUALITY_URL)
        assert air_params["latitude"] == round(PRECISE_LAT, COORD_PRECISION_AIR_QUALITY)
        assert air_params["longitude"] == round(
            PRECISE_LON, COORD_PRECISION_AIR_QUALITY
        )

        marine_params = _request_params(mocked, api.MARINE_URL)
        assert marine_params["latitude"] == round(PRECISE_LAT, COORD_PRECISION_MARINE)
        assert marine_params["longitude"] == round(PRECISE_LON, COORD_PRECISION_MARINE)

        geocode_params = _request_params(mocked, api.NOMINATIM_URL)
        assert geocode_params["lat"] == round(PRECISE_LAT, COORD_PRECISION_GEOCODE)
        assert geocode_params["lon"] == round(PRECISE_LON, COORD_PRECISION_GEOCODE)

        quake_params = _request_params(mocked, api.USGS_URL)
        assert quake_params["latitude"] == round(
            PRECISE_LAT, COORD_PRECISION_EARTHQUAKES
        )
        assert quake_params["longitude"] == round(
            PRECISE_LON, COORD_PRECISION_EARTHQUAKES
        )

        aurora_params = _request_params(mocked, api.AURORA_URL)
        assert "latitude" not in aurora_params
        assert "longitude" not in aurora_params
        assert "lat" not in aurora_params
        assert "lon" not in aurora_params

    # Exact coordinates remain available locally inside Home Assistant.
    data = config_entry.runtime_data.data
    assert data.latitude == PRECISE_LAT
    assert data.longitude == PRECISE_LON


async def test_marine_debug_log_uses_rounded_coordinates(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Inland marine debug logs do not expose raw GPS coordinates."""
    caplog.set_level(logging.DEBUG, logger="custom_components.vacation_mode.api")
    with aioresponses() as mocked:
        mocked.get(URLS["marine"], status=400, payload=payloads.MARINE_INLAND)
        async with aiohttp.ClientSession() as session:
            result = await api.async_get_marine(session, PRECISE_LAT, PRECISE_LON)

    assert result is None
    assert str(PRECISE_LAT) not in caplog.text
    assert str(PRECISE_LON) not in caplog.text
    assert str(round(PRECISE_LAT, COORD_PRECISION_MARINE)) in caplog.text
    assert str(round(PRECISE_LON, COORD_PRECISION_MARINE)) in caplog.text
