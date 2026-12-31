"""Calendar platform with the public holidays at the destination."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import MODULE_HOLIDAYS
from .coordinator import VacationModeConfigEntry, VacationModeCoordinator
from .entity import VacationModeEntity
from .models import Holiday


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VacationModeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the holiday calendar."""
    coordinator = entry.runtime_data
    if coordinator.modules.get(MODULE_HOLIDAYS):
        async_add_entities([VacationModeHolidayCalendar(coordinator)])


class VacationModeHolidayCalendar(VacationModeEntity, CalendarEntity):
    """Public holidays of the country and region the traveller is in."""

    _attr_translation_key = "holidays"

    def __init__(self, coordinator: VacationModeCoordinator) -> None:
        """Initialise the calendar."""
        super().__init__(coordinator, "holidays")

    @property
    def available(self) -> bool:
        """Return whether the holidays of the destination are known."""
        return super().available and self.coordinator.data.holidays is not None

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next public holiday.

        Home Assistant switches all-day events at its own midnight, so the date
        at home decides here. ``binary_sensor.*_public_holiday_today`` follows
        the date at the destination instead.
        """
        if (info := self.coordinator.data.holidays) is None:
            return None
        today = dt_util.now().date()
        upcoming = next((h for h in info.holidays if h.day >= today), None)
        return self._to_event(upcoming) if upcoming else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the holidays of the requested period."""
        # The end is exclusive, a holiday on its date only counts after midnight.
        last_day = (end_date - timedelta(microseconds=1)).date()
        return [
            self._to_event(holiday)
            for holiday in await self.coordinator.async_holidays_between(
                start_date.date(), last_day
            )
        ]

    def _to_event(self, holiday: Holiday) -> CalendarEvent:
        """Convert a holiday into an all-day event."""
        info = self.coordinator.data.holidays
        place = self.coordinator.data.place
        summary = holiday.local_name or holiday.name
        if holiday.name and holiday.name != summary:
            # "วันแม่แห่งชาติ" alone helps nobody who does not read Thai.
            summary = f"{summary} ({holiday.name})"
        country_code = info.country_code if info else ""
        return CalendarEvent(
            summary=summary,
            start=holiday.day,
            end=holiday.day + timedelta(days=1),
            description=", ".join(holiday.counties) or None,
            location=place.country if place else None,
            uid=f"{country_code}-{holiday.day.isoformat()}-{holiday.name}",
        )
