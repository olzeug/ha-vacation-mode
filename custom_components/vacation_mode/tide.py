"""Derive high and low tides from the modelled sea level.

Open-Meteo publishes an hourly sea level from an ocean model with a grid of
about 8 km. That is good enough to plan a day at the beach, but it knows
nothing about harbours, estuaries or sandbanks and must never be used for
navigation.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from .models import TideExtreme, TideInfo

TIDE_HIGH = "high"
TIDE_LOW = "low"
TIDE_RISING = "rising"
TIDE_FALLING = "falling"

# The moon passes once every 24.8 hours, and with it at least one high tide.
# Where the water takes longer to come back, the wind moves it: in real data
# from 26 coasts this never exceeds 27 hours with a tide, and is 43 hours and
# more in seas like the Baltic.
MAX_CYCLE = timedelta(hours=30)

# Smaller ups and downs are model noise or wind, not a tide worth reporting.
MIN_RANGE_M = 0.1

_HOUR = timedelta(hours=1)


def _refine(levels: Sequence[tuple[datetime, float]], index: int) -> TideExtreme | None:
    """Fit a parabola through an hourly peak to get its actual time and height."""
    if not 0 < index < len(levels) - 1:
        # The turning point lies outside of the series.
        return None
    (before_time, before), (time, level), (after_time, after) = levels[
        index - 1 : index + 2
    ]
    kind = TIDE_HIGH if level >= before and level >= after else TIDE_LOW
    curvature = before - 2 * level + after
    if (
        curvature == 0
        or time - before_time != after_time - time
        or time - before_time > _HOUR
    ):
        return TideExtreme(kind=kind, time=time, height=round(level, 2))
    shift = (before - after) / (2 * curvature)
    # Seconds would suggest a precision the model does not have.
    refined = time + (after_time - time) * shift + timedelta(seconds=30)
    return TideExtreme(
        kind=kind,
        time=refined.replace(second=0, microsecond=0),
        height=round(level - (before - after) * shift / 4, 2),
    )


def find_extremes(levels: Sequence[tuple[datetime, float]]) -> list[TideExtreme]:
    """Return the alternating high and low tides of an hourly series.

    A turning point only counts once the sea level has moved away from it by
    ``MIN_RANGE_M``, which drops noise as well as nearly tideless seas.
    """
    if not levels:
        return []

    pivots: list[int] = []
    low = high = 0
    rising: bool | None = None
    for index, (_, level) in enumerate(levels):
        if level > levels[high][1]:
            high = index
        if level < levels[low][1]:
            low = index
        if rising is not False and levels[high][1] - level >= MIN_RANGE_M:
            pivots.append(high)
            rising = False
            low = index
        elif rising is not True and level - levels[low][1] >= MIN_RANGE_M:
            pivots.append(low)
            rising = True
            high = index
    return [extreme for pivot in pivots if (extreme := _refine(levels, pivot))]


def _is_tidal(
    levels: Sequence[tuple[datetime, float]], extremes: Sequence[TideExtreme]
) -> bool:
    """Tell the rhythm of the moon from water that is pushed by the wind."""
    for kind in (TIDE_HIGH, TIDE_LOW):
        times = [
            levels[0][0],
            *(extreme.time for extreme in extremes if extreme.kind == kind),
            levels[-1][0],
        ]
        if any(
            later - earlier > MAX_CYCLE
            for earlier, later in zip(times, times[1:], strict=False)
        ):
            return False
    return True


def build_tide(levels: Sequence[tuple[datetime, float]]) -> TideInfo | None:
    """Build the tide summary, or None without any sea level."""
    if not levels:
        return None
    extremes = find_extremes(levels)
    if not _is_tidal(levels, extremes):
        extremes = []
    return TideInfo(levels=list(levels), extremes=extremes)


def level_at(tide: TideInfo, moment: datetime) -> float | None:
    """Interpolate the sea level between two hourly values."""
    for (start, before), (end, after) in zip(
        tide.levels, tide.levels[1:], strict=False
    ):
        if start <= moment <= end:
            share = (moment - start) / (end - start)
            return round(before + (after - before) * share, 2)
    return None


def next_extreme(
    tide: TideInfo, moment: datetime, kind: str | None = None
) -> TideExtreme | None:
    """Return the next high or low tide after a moment."""
    return next(
        (
            extreme
            for extreme in tide.extremes
            if extreme.time > moment and kind in (None, extreme.kind)
        ),
        None,
    )


def previous_extreme(tide: TideInfo, moment: datetime) -> TideExtreme | None:
    """Return the last high or low tide before a moment."""
    return next(
        (extreme for extreme in reversed(tide.extremes) if extreme.time <= moment),
        None,
    )


def direction(tide: TideInfo, moment: datetime) -> str | None:
    """Tell whether the water is currently rising or falling."""
    if (upcoming := next_extreme(tide, moment)) is not None:
        return TIDE_RISING if upcoming.kind == TIDE_HIGH else TIDE_FALLING
    return None


def tidal_range(tide: TideInfo, moment: datetime) -> float | None:
    """Difference between the turning points before and after a moment."""
    before = previous_extreme(tide, moment)
    after = next_extreme(tide, moment)
    if before is None or after is None:
        return None
    return round(abs(after.height - before.height), 2)
