"""Tests for the Vacation Mode sensor platforms."""

from __future__ import annotations

from datetime import date, timedelta
from zoneinfo import ZoneInfo

from aioresponses import aioresponses
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)

PREFIX = "vacation_mode_traveller"
DESTINATION_TZ = ZoneInfo("Asia/Bangkok")


@pytest.mark.usefixtures("setup_integration")
async def test_weather_sensors(hass: HomeAssistant) -> None:
    """Values taken from the Open-Meteo forecast.

    Current temperature, apparent temperature, humidity, pressure, wind
    speed and UV index are only exposed via the weather entity (see
    test_weather.py) to avoid duplicate entities.
    """
    assert hass.states.get(f"sensor.{PREFIX}_maximum_temperature_today").state == "31.2"

    # Open-Meteo returns local timestamps, the sensor exposes them in UTC.
    sunrise = hass.states.get(f"sensor.{PREFIX}_sunrise")
    assert sunrise.state == "2026-07-30T23:14:00+00:00"

    difference = hass.states.get(f"sensor.{PREFIX}_time_difference")
    assert difference.attributes["timezone"] == "Asia/Bangkok"
    assert difference.attributes["utc_offset_seconds"] == 25200


@pytest.mark.usefixtures("setup_integration")
async def test_local_time_sensor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The clock of the destination ticks on its own, once a minute."""
    entity_id = f"sensor.{PREFIX}_local_time"

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes["timezone"] == "Asia/Bangkok"
    # The name follows the place the traveller is in.
    assert state.attributes["friendly_name"].endswith("Local time Phuket")

    # async_fire_time_changed only forces a pending real-clock timer to run
    # early when the target is genuinely ahead of actual wall-clock time, so
    # the freeze target must be relative to "now" rather than a hardcoded
    # date, which would stop working as soon as that instant is in the past.
    target = dt_util.utcnow() + timedelta(minutes=5)
    freezer.move_to(target)
    async_fire_time_changed(hass, target)
    await hass.async_block_till_done()

    destination = target.astimezone(DESTINATION_TZ)
    state = hass.states.get(entity_id)
    assert state.state == destination.strftime("%H:%M")
    assert state.attributes["date"] == destination.date().isoformat()
    assert state.attributes["utc_offset"] == destination.strftime("%z")
    assert state.attributes["location"] == "Phuket"

    # A minute later without any coordinator refresh.
    target += timedelta(minutes=1)
    freezer.move_to(target)
    async_fire_time_changed(hass, target)
    await hass.async_block_till_done()

    assert hass.states.get(entity_id).state == target.astimezone(
        DESTINATION_TZ
    ).strftime("%H:%M")


async def test_local_time_name_follows_the_traveller(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Moving on renames the clock, the entity ID stays put."""
    entity_id = f"sensor.{PREFIX}_local_time"
    coordinator = setup_integration.runtime_data

    coordinator.data.place.city = "Chiang Mai"
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state.attributes["friendly_name"].endswith("Local time Chiang Mai")
    assert state.attributes["location"] == "Chiang Mai"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "setup_integration")
async def test_context_sensors(hass: HomeAssistant) -> None:
    """Values derived from the country and the remaining sources."""
    country = hass.states.get(f"sensor.{PREFIX}_country")
    assert country.state == "Thailand"
    assert country.attributes["country_code"] == "TH"
    assert country.attributes["city"] == "Phuket"

    distance = hass.states.get(f"sensor.{PREFIX}_distance_from_home")
    assert float(distance.state) == pytest.approx(9200, abs=500)

    rate = hass.states.get(f"sensor.{PREFIX}_exchange_rate")
    assert float(rate.state) == pytest.approx(37.842)
    assert rate.attributes["base_currency"] == "EUR"
    assert rate.attributes["local_currency"] == "THB"

    emergency = hass.states.get(f"sensor.{PREFIX}_emergency_number")
    assert emergency.state == "191"
    assert emergency.attributes["ambulance"] == "1669"

    assert hass.states.get(f"sensor.{PREFIX}_calling_code").state == "+66"
    assert hass.states.get(f"sensor.{PREFIX}_capital").state == "Bangkok"
    assert hass.states.get(f"sensor.{PREFIX}_languages").state == "Thai"

    assert hass.states.get(f"sensor.{PREFIX}_plug_type").state == "A, B, C, O"

    advisory = hass.states.get(f"sensor.{PREFIX}_travel_advisory")
    assert advisory.state == "situation_notice"
    assert advisory.attributes["summary"].startswith("Aktuelles: Vor Reisen")
    assert advisory.attributes["url"].endswith("/ReiseUndSicherheit/236302")

    quakes = hass.states.get(f"sensor.{PREFIX}_earthquakes_7_days")
    assert quakes.state == "2"
    # The strongest earthquake is the first (highest-magnitude) event.
    assert quakes.attributes["events"][0]["magnitude"] == 4.6

    # The payload fixture pins the holiday to a fixed calendar date, while
    # "days_until" is computed against the destination's current date.
    destination_today = dt_util.utcnow().astimezone(DESTINATION_TZ).date()
    expected_days_until = (date(2026, 8, 12) - destination_today).days

    holiday = hass.states.get(f"sensor.{PREFIX}_next_public_holiday")
    assert holiday.state == "วันแม่แห่งชาติ"
    assert holiday.attributes["date"] == "2026-08-12"
    assert holiday.attributes["days_until"] == expected_days_until

    holiday_date = hass.states.get(f"sensor.{PREFIX}_next_public_holiday_date")
    assert holiday_date.state == "2026-08-12"
    assert holiday_date.attributes["device_class"] == "date"


@pytest.mark.usefixtures("setup_integration")
async def test_marine_sensors(hass: HomeAssistant) -> None:
    """Coastal locations expose water temperature and waves."""
    assert hass.states.get(f"sensor.{PREFIX}_water_temperature").state == "29.8"
    waves = hass.states.get(f"sensor.{PREFIX}_wave_height")
    assert waves.state == "1.24"
    assert waves.attributes["wave_period"] == 7.2
    assert waves.attributes["swell_wave_height"] == 0.85
    assert waves.attributes["swell_wave_period"] == 9.4
    assert waves.attributes["swell_wave_direction"] == 240


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "setup_integration")
async def test_snow_and_elevation_sensors(hass: HomeAssistant) -> None:
    """Snow depth and elevation come straight from Open-Meteo."""
    snow = hass.states.get(f"sensor.{PREFIX}_snow_depth")
    assert snow is not None
    assert snow.state == "0.0"
    assert snow.attributes["snowfall"] == 0.0
    assert snow.attributes["snowfall_sum_today"] == 0.0

    elevation = hass.states.get(f"sensor.{PREFIX}_elevation")
    assert elevation is not None
    assert elevation.state == "18.0"


@pytest.mark.usefixtures("setup_integration")
async def test_trip_duration_sensor(hass: HomeAssistant) -> None:
    """Trip duration tracks how long the person has been away from home."""
    duration = hass.states.get(f"sensor.{PREFIX}_trip_duration")
    assert duration is not None
    assert duration.state == "0"
    assert duration.attributes["away"] is True
    assert duration.attributes["trip_start"] is not None


async def test_trip_duration_resets_at_home(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Returning home clears the trip start timestamp."""
    coordinator = setup_integration.runtime_data
    coordinator.data.trip_start = dt_util.utcnow() - timedelta(days=5, hours=3)
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    duration = hass.states.get(f"sensor.{PREFIX}_trip_duration")
    assert duration.state == "5"
    assert duration.attributes["duration_hours"] == 123.0

    hass.states.async_set(
        "person.traveller",
        "home",
        {"latitude": 53.1435, "longitude": 8.2146},
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    duration = hass.states.get(f"sensor.{PREFIX}_trip_duration")
    assert duration.state == "0"
    assert duration.attributes["away"] is False
    assert duration.attributes["trip_start"] is None


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "setup_integration")
async def test_aurora_sensors(hass: HomeAssistant) -> None:
    """Aurora Kp index and visibility estimate from NOAA SWPC."""
    kp = hass.states.get(f"sensor.{PREFIX}_aurora_kp_index")
    assert kp is not None
    assert kp.state == "5.33"
    assert kp.attributes["chance"] == "none"
    assert kp.attributes["min_latitude"] == 59.5
    assert kp.attributes["cloud_cover"] == 55
    assert kp.attributes["observed_at"] == "2026-07-30T11:59:00+00:00"

    chance = hass.states.get(f"sensor.{PREFIX}_aurora_chance")
    assert chance is not None
    assert chance.state == "none"


async def test_trip_duration_restored_after_restart(
    hass: HomeAssistant,
    set_states: None,
    mock_sources: aioresponses,
    config_entry: MockConfigEntry,
) -> None:
    """The earlier persisted trip_start survives a restart when still away."""
    persisted_start = dt_util.utcnow() - timedelta(days=7, hours=6)
    mock_restore_cache(
        hass,
        [
            State(
                f"sensor.{PREFIX}_trip_duration",
                "7",
                {
                    "away": True,
                    "trip_start": persisted_start.isoformat(),
                    "duration_hours": 174.0,
                },
            )
        ],
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    duration = hass.states.get(f"sensor.{PREFIX}_trip_duration")
    assert duration is not None
    assert duration.state == "7"
    assert duration.attributes["away"] is True
    assert duration.attributes["trip_start"] == persisted_start.isoformat()
    assert duration.attributes["duration_hours"] == 174.0


@pytest.mark.usefixtures("setup_integration")
async def test_binary_sensors(hass: HomeAssistant) -> None:
    """Country facts and the travel advisory as a yes/no verdict."""
    tap_water = hass.states.get(f"binary_sensor.{PREFIX}_tap_water")
    assert tap_water.state == STATE_ON
    assert tap_water.attributes["rating"] == "unsafe"

    warning = hass.states.get(f"binary_sensor.{PREFIX}_travel_warning")
    assert warning.state == STATE_ON
    assert warning.attributes["level"] == "situation_notice"
    assert warning.attributes["summary"].startswith("Aktuelles: Vor Reisen")
    assert warning.attributes["url"].endswith("/ReiseUndSicherheit/236302")

    assert (
        hass.states.get(f"binary_sensor.{PREFIX}_public_holiday_today").state
        == STATE_OFF
    )


async def test_holiday_days_until_uses_destination_date(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """days_until follows the destination's calendar date, not HA's."""
    # At 2026-08-11T19:00:00Z, it is already 2026-08-12 02:00 in Asia/Bangkok (+07:00),
    # while UTC (and HA default TZ) is still on 2026-08-11.
    freezer.move_to("2026-08-11T19:00:00+00:00")
    coordinator = setup_integration.runtime_data
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    holiday = hass.states.get(f"sensor.{PREFIX}_next_public_holiday")
    assert holiday.attributes["date"] == "2026-08-12"
    assert holiday.attributes["days_until"] == 0


@pytest.mark.usefixtures("setup_integration")
async def test_detail_sensors_start_disabled(hass: HomeAssistant) -> None:
    """Niche values create no state, a related entity still carries them."""
    for key in ("pm2_5", "pm10", "elevation", "next_holiday_date", "aurora_kp"):
        assert hass.states.get(f"sensor.{PREFIX}_{key}") is None

    air = hass.states.get(f"sensor.{PREFIX}_air_quality_index")
    assert {"pm2_5", "pm10", "ozone", "nitrogen_dioxide"} <= set(air.attributes)
    assert "elevation" in hass.states.get(f"sensor.{PREFIX}_country").attributes
    assert "kp_index" in hass.states.get(f"sensor.{PREFIX}_aurora_chance").attributes
