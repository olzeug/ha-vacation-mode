"""Tests for Vacation Mode diagnostics."""

from __future__ import annotations

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vacation_mode.diagnostics import (
    async_get_config_entry_diagnostics,
)


@pytest.mark.usefixtures("setup_integration")
async def test_diagnostics_redacts_coordinates_and_places(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Diagnostics redact coordinates and place names while keeping metadata."""
    result = await async_get_config_entry_diagnostics(hass, config_entry)

    assert result["last_update_success"] is True
    assert result["failing_sources"] == []
    assert "modules" in result

    data = result["data"]
    assert data["latitude"] == REDACTED
    assert data["longitude"] == REDACTED
    assert data["geocoding"]["country_code"] == "TH"
    assert data["geocoding"]["city"] == REDACTED
    assert data["geocoding"]["state"] == REDACTED
    assert data["geocoding"]["display_name"] == REDACTED
    assert data["earthquakes"]["events"][0]["place"] == REDACTED
    assert data["earthquakes"]["events"][0]["magnitude"] == 4.6
