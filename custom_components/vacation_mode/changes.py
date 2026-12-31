"""Detect the changes worth an event.

The last known situation is persisted, so a restart neither repeats an old
warning nor swallows a border crossing that happened while Home Assistant was
down. The very first look at a source only sets the baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ADVISORY_LEVELS,
    ADVISORY_NONE,
    DOMAIN,
    EARTHQUAKE_ALERT_MAGNITUDE,
    EARTHQUAKE_ALERT_NEAR_KM,
    EARTHQUAKE_ALERT_NEAR_MAGNITUDE,
    EVENT_COUNTRY_CHANGED,
    EVENT_EARTHQUAKE,
    EVENT_NATURAL_EVENT,
    EVENT_TRAVEL_ADVISORY,
    GDACS_ALERT_GREEN,
    GDACS_ALERT_LEVELS,
)
from .models import Earthquake, VacationModeData

STORAGE_VERSION = 1

# Earthquakes appear in the feed with some delay, but after a longer downtime
# nobody wants to hear about last week's.
_PUBLICATION_DELAY = timedelta(hours=2)
_MAX_AGE = timedelta(days=1)
# Forget reported events once they cannot reappear in the feeds any more.
_REMEMBER = timedelta(days=60)


def change_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return the storage of the last known situation of one entry."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


@dataclass(slots=True)
class Change:
    """Something that just happened, ready to be fired."""

    event_type: str
    attributes: dict[str, Any] = field(default_factory=dict)


def _iso(value: datetime | None) -> str | None:
    """Format an optional timestamp."""
    return value.isoformat() if value else None


def is_noticeable(quake: Earthquake) -> bool:
    """Tell whether an earthquake is strong or close enough for an alert."""
    if quake.magnitude >= EARTHQUAKE_ALERT_MAGNITUDE:
        return True
    return (
        quake.magnitude >= EARTHQUAKE_ALERT_NEAR_MAGNITUDE
        and quake.distance_km is not None
        and quake.distance_km <= EARTHQUAKE_ALERT_NEAR_KM
    )


class ChangeDetector:
    """Compares every update with the last known situation."""

    def __init__(self, stored: dict[str, Any] | None = None) -> None:
        """Continue from a persisted situation, or start without one."""
        self.state: dict[str, Any] = dict(stored or {})

    def country(self, data: VacationModeData) -> list[Change]:
        """Report that the traveller entered another country."""
        if data.place is None or not (code := data.place.country_code):
            return []
        previous = self.state.get("country")
        self.state["country"] = {"code": code, "name": data.place.country}
        if previous is None or previous["code"] == code:
            return []
        return [
            Change(
                EVENT_COUNTRY_CHANGED,
                {
                    "country": data.place.country,
                    "country_code": code,
                    "previous_country": previous["name"],
                    "previous_country_code": previous["code"],
                },
            )
        ]

    def warnings(
        self, data: VacationModeData, advisory_source: str, now: datetime
    ) -> list[Change]:
        """Report new travel advisories, earthquakes and natural events."""
        return [
            *self._advisory(data, advisory_source),
            *self._earthquakes(data, now),
            *self._natural_events(data, now),
        ]

    def _advisory(self, data: VacationModeData, source: str) -> list[Change]:
        """Report an advisory that is new for this country or got stricter."""
        advisory = data.advisory
        if (
            advisory is None
            or "advisory" in data.errors
            or data.place is None
            or not (code := data.place.country_code)
        ):
            return []
        previous = self.state.get("advisory")
        self.state["advisory"] = {
            "country": code,
            "source": source,
            "level": advisory.level,
        }
        # The levels of two authorities are not comparable.
        if previous is None or previous["source"] != source:
            return []
        same_country = previous["country"] == code
        previous_level = previous["level"] if same_country else ADVISORY_NONE
        if ADVISORY_LEVELS.index(advisory.level) <= ADVISORY_LEVELS.index(
            previous_level
        ):
            return []
        return [
            Change(
                EVENT_TRAVEL_ADVISORY,
                {
                    "title": advisory.title
                    or advisory.country_name
                    or data.place.country,
                    "country": data.place.country,
                    "country_code": code,
                    "level": advisory.level,
                    "previous_level": previous_level,
                    "summary": advisory.summary,
                    "url": advisory.url,
                },
            )
        ]

    def _earthquakes(self, data: VacationModeData, now: datetime) -> list[Change]:
        """Report noticeable earthquakes since the last look."""
        if data.earthquakes is None or "earthquakes" in data.errors:
            return []
        stored = self.state.get("earthquakes")
        reported: dict[str, str] = self._recent((stored or {}).get("reported"), now)
        checked_at = (
            dt_util.parse_datetime(stored["checked_at"]) if stored else None
        ) or now
        self.state["earthquakes"] = {
            "checked_at": now.isoformat(),
            "reported": reported,
        }

        since = max(checked_at - _PUBLICATION_DELAY, now - _MAX_AGE)
        changes = []
        for quake in sorted(
            data.earthquakes.events, key=lambda event: event.time or since
        ):
            if (
                quake.event_id is None
                or quake.event_id in reported
                or quake.time is None
                or quake.time < since
                or not is_noticeable(quake)
            ):
                continue
            reported[quake.event_id] = now.isoformat()
            if stored is None:
                continue
            changes.append(
                Change(
                    EVENT_EARTHQUAKE,
                    {
                        "title": f"M {quake.magnitude:.1f} - {quake.place or ''}".strip(
                            " -"
                        ),
                        "magnitude": quake.magnitude,
                        "distance_km": quake.distance_km,
                        "depth_km": quake.depth_km,
                        "time": _iso(quake.time),
                        "latitude": quake.latitude,
                        "longitude": quake.longitude,
                        "url": quake.url,
                    },
                )
            )
        return changes

    def _natural_events(self, data: VacationModeData, now: datetime) -> list[Change]:
        """Report events reaching a higher GDACS alert level than before."""
        if data.natural_events is None or "natural_events" in data.errors:
            return []
        stored = self.state.get("natural_events")
        known: dict[str, dict[str, str]] = {
            key: value
            for key, value in (stored or {}).items()
            if (seen := dt_util.parse_datetime(value["seen"])) is not None
            and now - seen < _REMEMBER
        }
        self.state["natural_events"] = known

        changes = []
        for event in data.natural_events:
            previous = known.get(event.event_id, {}).get("level", GDACS_ALERT_GREEN)
            raised = GDACS_ALERT_LEVELS.index(
                event.alert_level
            ) > GDACS_ALERT_LEVELS.index(previous)
            known[event.event_id] = {
                # Dropping back to a lower level must not re-arm the alert.
                "level": event.alert_level if raised else previous,
                "seen": now.isoformat(),
            }
            if stored is None or not raised:
                continue
            changes.append(
                Change(
                    EVENT_NATURAL_EVENT,
                    {
                        "title": event.name,
                        "category": event.category,
                        "alert_level": event.alert_level,
                        "previous_alert_level": previous,
                        "severity": event.severity,
                        "distance_km": event.distance_km,
                        "latitude": event.latitude,
                        "longitude": event.longitude,
                        "url": event.url,
                    },
                )
            )
        return changes

    @staticmethod
    def _recent(reported: dict[str, str] | None, now: datetime) -> dict[str, str]:
        """Drop reported earthquakes that are long gone from the feed."""
        return {
            key: stamp
            for key, stamp in (reported or {}).items()
            if (seen := dt_util.parse_datetime(stamp)) is not None
            and now - seen < _REMEMBER
        }
