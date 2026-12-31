"""Tests for the Vacation Mode data update coordinator."""

from __future__ import annotations

from datetime import timedelta
import logging

from aioresponses import aioresponses
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vacation_mode.api import NAGER_URL, UK_FCDO_API_URL
from custom_components.vacation_mode.const import (
    ADVISORY_NONE,
    ADVISORY_PARTIAL,
    ADVISORY_SITUATION,
    CONF_TRAVEL_ADVICE_SOURCE,
    LOCATION_CHANGE_THRESHOLD_M,
    TRAVEL_ADVICE_SOURCE_UK,
    TTL_TRAVEL_ADVICE,
)

from . import payloads
from .conftest import PERSON_ENTITY, URLS, register_sources


@pytest.mark.usefixtures("setup_integration")
async def test_update_success(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Every source contributes its part to the coordinator data."""
    data = config_entry.runtime_data.data

    assert data.errors == {}
    assert data.place is not None
    assert data.place.country == "Thailand"
    assert data.place.country_code == "TH"
    assert data.country is not None
    assert data.country.currency == "THB"
    assert data.country.emergency["general"] == "191"
    assert data.weather is not None
    assert data.weather.current["temperature_2m"] == 29.4
    assert data.weather.utc_offset_seconds == 25200
    assert len(data.weather.daily) == 7
    assert len(data.weather.hourly) == 24
    assert data.air_quality is not None
    assert data.air_quality["european_aqi"] == 34
    assert data.marine is not None
    assert data.marine.current["sea_surface_temperature"] == 29.8
    assert data.holidays is not None
    assert len(data.holidays.holidays) == 3
    assert data.currency is not None
    assert data.currency.rate == pytest.approx(37.842)
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_SITUATION
    assert data.advisory.summary is not None
    assert data.advisory.summary.startswith("Aktuelles: Vor Reisen")
    assert data.advisory.last_changes == (
        "Letzte Änderungen: Sicherheit, Redaktionelle Änderungen"
    )
    assert data.advisory.url == (
        "https://www.auswaertiges-amt.de/de/ReiseUndSicherheit/236302"
    )
    assert data.earthquakes is not None
    assert data.earthquakes.count == 2
    assert data.earthquakes.strongest.magnitude == 4.6
    # Phuket is roughly 9000 km away from the configured home zone.
    assert data.distance_home == pytest.approx(9200, abs=500)


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_partial_failure_keeps_other_sources(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """A failing source is recorded but does not affect the others."""
    with aioresponses() as mocked:
        register_sources(mocked, failing={"air_quality"})
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED
    data = config_entry.runtime_data.data

    assert "air_quality" in data.errors
    assert data.air_quality is None
    assert data.weather is not None
    assert data.weather.current["temperature_2m"] == 29.4
    assert data.currency is not None
    assert data.earthquakes is not None
    assert (
        hass.states.get("weather.vacation_mode_traveller_weather").attributes[
            "temperature"
        ]
        == 29.4
    )
    assert (
        hass.states.get("sensor.vacation_mode_traveller_pm2_5").state == "unavailable"
    )


async def test_advisory_without_article_keeps_the_level(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """A missing article only costs the summary, not the advisory itself."""
    with aioresponses() as mocked:
        register_sources(mocked, failing={"advisory_article"})
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_SITUATION
    assert data.advisory.summary is None
    assert data.advisory.last_changes is None


async def test_inland_location_has_no_marine_data(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """Missing marine data is not treated as an error."""
    with aioresponses() as mocked:
        mocked.get(
            URLS["marine"],
            status=400,
            payload=payloads.MARINE_INLAND,
            repeat=True,
        )
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert data.marine is None
    assert "marine" not in data.errors
    assert data.weather is not None


async def test_marine_server_error_is_reported(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Non-400 marine errors (e.g. HTTP 500 or timeout) must not look inland."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    with aioresponses() as mocked:
        mocked.get(URLS["marine"], status=500, repeat=True)
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert data.marine is None
    assert "marine" in data.errors
    assert any(
        record.levelno == logging.WARNING and "marine" in record.message
        for record in caplog.records
    )


async def test_regional_holidays_filtered_by_region_code(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Regional holidays only appear when the Nominatim region matches counties."""
    freezer.move_to("2026-11-01T10:00:00+00:00")
    german_place = {
        **payloads.NOMINATIM,
        "display_name": "Berlin, Deutschland",
        "address": {
            "city": "Berlin",
            "state": "Berlin",
            "country": "Deutschland",
            "country_code": "de",
            "ISO3166-2-lvl4": "DE-BE",
        },
    }
    german_holidays = [
        {
            "date": "2026-11-01",
            "localName": "Allerheiligen",
            "name": "All Saints' Day",
            "countryCode": "DE",
            "global": False,
            "counties": ["DE-BW", "DE-BY", "DE-NW", "DE-RP", "DE-SL"],
        },
        {
            "date": "2026-12-25",
            "localName": "Erster Weihnachtstag",
            "name": "Christmas Day",
            "countryCode": "DE",
            "global": True,
            "counties": None,
        },
    ]
    with aioresponses() as mocked:
        mocked.get(URLS["geocode"], payload=german_place, repeat=True)
        mocked.get(f"{NAGER_URL}/2026/DE", payload=german_holidays, repeat=True)
        mocked.get(f"{NAGER_URL}/2027/DE", payload=[], repeat=True)
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert data.place is not None
    assert data.place.region_code == "DE-BE"
    assert data.holidays is not None
    # Allerheiligen does not apply in Berlin (DE-BE).
    assert data.holidays.today is None
    assert data.holidays.next is not None
    assert data.holidays.next.local_name == "Erster Weihnachtstag"


async def test_forecast_respects_dst_transition(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """Forecast timestamps use the IANA timezone so DST offsets change per day."""
    dst_days = [f"2026-03-{day:02d}" for day in range(27, 32)] + [
        "2026-04-01",
        "2026-04-02",
    ]
    dst_forecast = {
        **payloads.FORECAST,
        "utc_offset_seconds": 3600,
        "timezone": "Europe/Berlin",
        "daily": {
            **payloads.FORECAST["daily"],
            "time": dst_days,
            "sunrise": [f"{day}T06:15" for day in dst_days],
            "sunset": [f"{day}T18:45" for day in dst_days],
        },
    }
    with aioresponses() as mocked:
        mocked.get(URLS["forecast"], payload=dst_forecast, repeat=True)
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    daily = config_entry.runtime_data.data.weather.daily
    # 2026-03-28 is CET (+01:00); 2026-03-30 is after DST switch -> CEST (+02:00).
    assert daily[1]["datetime"].isoformat() == "2026-03-28T00:00:00+01:00"
    assert daily[3]["datetime"].isoformat() == "2026-03-30T00:00:00+02:00"
    assert daily[1]["sunrise"].isoformat() == "2026-03-28T06:15:00+01:00"
    assert daily[3]["sunrise"].isoformat() == "2026-03-30T06:15:00+02:00"


async def test_holidays_use_destination_date(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """holiday_today uses the destination's date instead of HA's timezone."""
    # At 2026-08-11T19:00:00Z, it is already 2026-08-12 02:00 in Asia/Bangkok (+07:00).
    freezer.move_to("2026-08-11T19:00:00+00:00")
    with aioresponses() as mocked:
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert data.holidays is not None
    assert data.holidays.today is not None
    assert data.holidays.today.day.isoformat() == "2026-08-12"
    assert (
        hass.states.get(
            "binary_sensor.vacation_mode_traveller_public_holiday_today"
        ).state
        == "on"
    )


async def test_geocoding_failure_leaves_country_modules_empty(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """Without a country the location independent sources still work."""
    with aioresponses() as mocked:
        register_sources(mocked, failing={"geocode"})
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "geocode" in data.errors
    assert data.place is None
    assert data.country is None
    assert data.holidays is None
    assert data.currency is None
    assert data.weather is not None
    assert data.earthquakes is not None


async def test_setup_succeeds_without_coordinates(
    hass: HomeAssistant,
    mock_sources: aioresponses,
    config_entry: MockConfigEntry,
) -> None:
    """A person without coordinates yet must not block setup of the entry."""
    hass.states.async_set(PERSON_ENTITY, "unknown", {})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.LOADED
    data = config_entry.runtime_data.data
    assert data.latitude is None
    assert data.longitude is None
    assert data.place is None
    assert data.weather is None


@pytest.mark.usefixtures("setup_integration")
async def test_small_movement_does_not_trigger_refresh(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Moving less than the threshold only recomputes the local values."""
    coordinator = config_entry.runtime_data
    before = coordinator.data.distance_home

    hass.states.async_set(
        PERSON_ENTITY,
        "not_home",
        {
            "latitude": payloads.LATITUDE + 0.01,
            "longitude": payloads.LONGITUDE,
        },
    )
    await hass.async_block_till_done()

    assert coordinator.data.latitude == pytest.approx(payloads.LATITUDE + 0.01)
    assert coordinator.data.distance_home != before
    assert coordinator.data.place is not None


@pytest.mark.usefixtures("setup_integration")
async def test_large_movement_triggers_refresh(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Moving further than the threshold requests a full refresh."""
    coordinator = config_entry.runtime_data
    degrees = (LOCATION_CHANGE_THRESHOLD_M / 111_000) * 3

    hass.states.async_set(
        PERSON_ENTITY,
        "not_home",
        {
            "latitude": payloads.LATITUDE + degrees,
            "longitude": payloads.LONGITUDE,
        },
    )
    await hass.async_block_till_done()
    await coordinator.async_refresh()

    assert coordinator.last_update_success
    assert coordinator.data.latitude == pytest.approx(payloads.LATITUDE + degrees)


async def test_large_movement_drops_stale_location_fallbacks(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """After moving far away, failed sources must not reuse the old location's data."""
    with aioresponses() as mocked:
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    assert coordinator.data.weather is not None
    assert coordinator.data.air_quality is not None
    assert coordinator.data.earthquakes is not None

    degrees = (LOCATION_CHANGE_THRESHOLD_M / 111_000) * 3
    hass.states.async_set(
        PERSON_ENTITY,
        "not_home",
        {
            "latitude": payloads.LATITUDE + degrees,
            "longitude": payloads.LONGITUDE,
        },
    )
    with aioresponses() as mocked:
        register_sources(mocked, failing={"forecast", "air_quality", "earthquakes"})
        await coordinator.async_refresh()

    data = coordinator.data
    assert "weather" in data.errors
    assert "air_quality" in data.errors
    assert "earthquakes" in data.errors
    assert data.weather is None
    assert data.air_quality is None
    assert data.earthquakes is None


async def test_home_state_falls_back_to_home_zone_coordinates(
    hass: HomeAssistant,
    mock_sources: aioresponses,
    config_entry: MockConfigEntry,
) -> None:
    """A person marked home without GPS attributes uses zone.home coordinates."""
    hass.states.async_set(
        "zone.home",
        "zoning",
        {"latitude": 52.52, "longitude": 13.405},
    )
    hass.states.async_set(PERSON_ENTITY, "home", {"in_zones": ["zone.home"]})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert data.latitude == pytest.approx(52.52)
    assert data.longitude == pytest.approx(13.405)
    assert data.distance_home == 0.0
    assert data.weather is not None


async def test_named_zone_falls_back_via_in_zones_and_name(
    hass: HomeAssistant,
    mock_sources: aioresponses,
    config_entry: MockConfigEntry,
) -> None:
    """A person in a non-home zone without GPS attributes uses that zone's coords."""
    hass.states.async_set(
        "zone.work",
        "zoning",
        {"friendly_name": "Work", "latitude": 48.137, "longitude": 11.576},
    )
    # First via in_zones
    hass.states.async_set(PERSON_ENTITY, "Work", {"in_zones": ["zone.work"]})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    assert coordinator.data.latitude == pytest.approx(48.137)
    assert coordinator.data.longitude == pytest.approx(11.576)

    # Without in_zones, fallback matches zone friendly name
    hass.states.async_set(PERSON_ENTITY, "Work", {})
    await coordinator.async_refresh()
    assert coordinator.data.latitude == pytest.approx(48.137)
    assert coordinator.data.longitude == pytest.approx(11.576)


async def test_source_failure_logs_warning_once_and_info_on_recovery(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Rate-limit failure warnings per source and log recovery at INFO."""
    caplog.set_level(logging.DEBUG, logger="custom_components.vacation_mode")
    with aioresponses() as mocked:
        register_sources(mocked, failing={"advisory"})
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    assert (
        hass.states.get("sensor.vacation_mode_traveller_travel_advisory").state
        == "unavailable"
    )
    assert (
        hass.states.get("binary_sensor.vacation_mode_traveller_travel_warning").state
        == "unavailable"
    )
    warnings = [
        record
        for record in caplog.records
        if record.levelno == logging.WARNING and "advisory" in record.message
    ]
    assert len(warnings) == 1

    # Second consecutive failure stays at DEBUG, no duplicate WARNING.
    caplog.clear()
    with aioresponses() as mocked:
        register_sources(mocked, failing={"advisory"})
        await coordinator.async_refresh()

    assert not any(
        record.levelno == logging.WARNING and "advisory" in record.message
        for record in caplog.records
    )
    assert any(
        record.levelno == logging.DEBUG
        and "advisory" in record.message
        and "still failing" in record.message
        for record in caplog.records
    )

    # Recovery clears the failure flag and logs at INFO.
    caplog.clear()
    with aioresponses() as mocked:
        register_sources(mocked)
        await coordinator.async_refresh()

    assert any(
        record.levelno == logging.INFO
        and "advisory" in record.message
        and "recovered" in record.message
        for record in caplog.records
    )
    assert (
        hass.states.get("sensor.vacation_mode_traveller_travel_advisory").state
        == ADVISORY_SITUATION
    )


async def test_advisory_failure_reuses_cache_and_marks_stale(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """When an expired advisory fails to refresh, keep cached data and flag it."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    with aioresponses() as mocked:
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    coordinator = config_entry.runtime_data
    freezer.move_to(dt_util.utcnow() + TTL_TRAVEL_ADVICE + timedelta(minutes=1))

    caplog.clear()
    with aioresponses() as mocked:
        register_sources(mocked, failing={"advisory"})
        await coordinator.async_refresh()

    data = coordinator.data
    assert "advisory" in data.errors
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_SITUATION

    advisory_state = hass.states.get("sensor.vacation_mode_traveller_travel_advisory")
    assert advisory_state.state == ADVISORY_SITUATION
    assert advisory_state.attributes["stale"] is True
    assert "source_error" in advisory_state.attributes

    warning_state = hass.states.get(
        "binary_sensor.vacation_mode_traveller_travel_warning"
    )
    assert warning_state.state == "on"
    assert warning_state.attributes["stale"] is True
    assert "source_error" in warning_state.attributes

    assert any(
        record.levelno == logging.WARNING
        and "advisory" in record.message
        and "cached" in record.message
        for record in caplog.records
    )

    # Once the source recovers, stale/source_error attributes disappear.
    with aioresponses() as mocked:
        register_sources(mocked)
        await coordinator.async_refresh()

    advisory_state = hass.states.get("sensor.vacation_mode_traveller_travel_advisory")
    assert "stale" not in advisory_state.attributes
    assert "source_error" not in advisory_state.attributes


async def test_germany_reports_no_advisory_without_warning(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Germany has no Foreign Office advisory and must not log a failure warning."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    germany_place = {
        **payloads.NOMINATIM,
        "address": {
            "city": "Berlin",
            "state": "Berlin",
            "country": "Deutschland",
            "country_code": "de",
        },
        "display_name": "Berlin, Deutschland",
    }
    with aioresponses() as mocked:
        mocked.get(URLS["geocode"], payload=germany_place, repeat=True)
        register_sources(mocked, failing={"advisory"})
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_NONE
    assert (
        hass.states.get("sensor.vacation_mode_traveller_travel_advisory").state
        == ADVISORY_NONE
    )
    assert (
        hass.states.get("binary_sensor.vacation_mode_traveller_travel_warning").state
        == "off"
    )
    assert not any(
        record.levelno == logging.WARNING and "advisory" in record.message
        for record in caplog.records
    )


async def test_missing_advisory_entry_is_not_a_source_error(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A valid AA payload without an entry for the country logs no warning."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    with aioresponses() as mocked:
        mocked.get(URLS["advisory"], payload={"response": {}}, repeat=True)
        register_sources(mocked)
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is None
    assert (
        hass.states.get("sensor.vacation_mode_traveller_travel_advisory").state
        == "unavailable"
    )
    assert not any(
        record.levelno == logging.WARNING and "advisory" in record.message
        for record in caplog.records
    )


async def test_uk_fcdo_advisory_source(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
) -> None:
    """When UK FCDO is selected, fetch and normalize the GOV.UK payload."""
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        config_entry,
        options={
            **config_entry.options,
            CONF_TRAVEL_ADVICE_SOURCE: TRAVEL_ADVICE_SOURCE_UK,
        },
    )
    fcdo_payload = {
        "title": "Thailand travel advice",
        "base_path": "/foreign-travel-advice/thailand",
        "public_updated_at": "2026-12-22T09:22:57+00:00",
        "description": "FCDO travel advice for Thailand.",
        "details": {
            "alert_status": ["avoid_all_but_essential_travel_to_parts"],
            "change_description": "Updated entry requirements.",
            "country": {"name": "Thailand"},
        },
    }
    with aioresponses() as mocked:
        mocked.get(f"{UK_FCDO_API_URL}/thailand", payload=fcdo_payload, repeat=True)
        register_sources(mocked)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_PARTIAL
    assert data.advisory.title == "Thailand travel advice"
    assert data.advisory.country_name == "Thailand"
    assert data.advisory.summary == "FCDO travel advice for Thailand."
    assert data.advisory.last_changes == "Updated entry requirements."
    assert data.advisory.url == "https://www.gov.uk/foreign-travel-advice/thailand"


async def test_uk_fcdo_uk_reports_no_advisory_without_warning(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """United Kingdom has no UK FCDO foreign advisory and logs no warning."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        config_entry,
        options={
            **config_entry.options,
            CONF_TRAVEL_ADVICE_SOURCE: TRAVEL_ADVICE_SOURCE_UK,
        },
    )
    uk_place = {
        **payloads.NOMINATIM,
        "address": {
            "city": "London",
            "state": "England",
            "country": "United Kingdom",
            "country_code": "gb",
        },
        "display_name": "London, United Kingdom",
    }
    with aioresponses() as mocked:
        mocked.get(URLS["geocode"], payload=uk_place, repeat=True)
        register_sources(mocked)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is not None
    assert data.advisory.level == ADVISORY_NONE
    assert data.advisory.country_name == "United Kingdom"
    assert not any(
        record.levelno == logging.WARNING and "advisory" in record.message
        for record in caplog.records
    )


async def test_uk_fcdo_404_is_not_a_source_error(
    hass: HomeAssistant,
    set_states: None,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A 404 from UK FCDO means no advisory page exists for that territory."""
    caplog.set_level(logging.WARNING, logger="custom_components.vacation_mode")
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        config_entry,
        options={
            **config_entry.options,
            CONF_TRAVEL_ADVICE_SOURCE: TRAVEL_ADVICE_SOURCE_UK,
        },
    )
    with aioresponses() as mocked:
        mocked.get(f"{UK_FCDO_API_URL}/thailand", status=404, repeat=True)
        register_sources(mocked)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    data = config_entry.runtime_data.data
    assert "advisory" not in data.errors
    assert data.advisory is None
    assert not any(
        record.levelno == logging.WARNING and "advisory" in record.message
        for record in caplog.records
    )
