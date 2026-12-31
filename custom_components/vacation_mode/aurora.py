"""Local estimate of the chance to see the aurora.

NOAA only publishes global data. Everything that depends on the traveller's
position (viewing distance, geomagnetic latitude, darkness and clouds) is
derived here, so no coordinates ever leave Home Assistant.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
import math
from typing import Any

from astral import Observer
from astral.sun import elevation

from .const import (
    AURORA_CHANCE_HIGH,
    AURORA_CHANCE_LEVELS,
    AURORA_CHANCE_LOW,
    AURORA_CHANCE_MODERATE,
    AURORA_CHANCE_NONE,
)
from .geomagnetic import GeomagneticGrid
from .models import (
    AuroraActivity,
    AuroraInfo,
    AuroraNight,
    KpForecast,
    WeatherData,
)

LIMIT_DAYLIGHT = "daylight"
LIMIT_TWILIGHT = "twilight"
LIMIT_CLOUDS = "clouds"

# The aurora is 100 km and more above the ground, so it is visible low above
# the horizon from up to about 1000 km away.
VIEWING_DISTANCE_KM = 1000.0
_OVERHEAD_KM = 100.0
_KM_PER_DEGREE = 111.2
# No aurora is ever modelled closer to the equator.
LOWEST_CELL_LATITUDE = 30.0

# Local OVATION probability in percent from which each level applies.
_PROBABILITY_LEVELS = (
    (40.0, AURORA_CHANCE_HIGH),
    (15.0, AURORA_CHANCE_MODERATE),
    (3.0, AURORA_CHANCE_LOW),
)

# NOAA's equatorward boundary of the oval at local midnight: 66.5 degrees
# geomagnetic latitude at Kp 0, moving about 2 degrees per Kp step.
_BOUNDARY_KP0 = 66.5
_BOUNDARY_PER_KP = 2.05
# Beyond the boundary it is still visible towards the pole for this many
# degrees, and this far inside it the oval itself is on the equator side.
_HORIZON_MARGIN = 5.0
_INSIDE_MARGIN = 3.0
_POLAR_CAP_MARGIN = 18.0
_KP_HIGH = 4.0
# The oval is not centred on the pole but shifted by about four degrees towards
# the night side, so it is closest around midnight.
_NIGHT_SIDE_SHIFT = 4.0

# Sun elevation in degrees: civil twilight is too bright, nautical twilight
# only shows strong displays.
_SUN_DARK_ENOUGH = -6.0
_SUN_FULLY_DARK = -12.0

_CLOUDS_BROKEN = 50.0
_CLOUDS_OVERCAST = 80.0

_STEP = timedelta(minutes=30)
KP_INTERVAL = timedelta(hours=3)
# Older NOAA model runs say nothing about the current sky.
_NOWCAST_MAX_AGE = timedelta(hours=3)
MAX_NIGHTS = 3
# A later night only counts if the forecast reaches this far past midnight.
_REQUIRED_COVERAGE = timedelta(hours=2)


def visible_probability(
    coordinates: Iterable[Sequence[float]], latitude: float, longitude: float
) -> float:
    """Highest aurora probability in sight, weighted by its distance.

    ``coordinates`` are ``(longitude, latitude, probability)`` cells of the
    global OVATION grid. An aurora straight above counts fully, one at the
    edge of the viewing distance hardly at all.
    """
    reach = VIEWING_DISTANCE_KM / _KM_PER_DEGREE
    sin_lat = math.sin(math.radians(latitude))
    cos_lat = math.cos(math.radians(latitude))
    best = 0.0
    for cell_longitude, cell_latitude, value in coordinates:
        # The weight never exceeds one, so weaker cells cannot win.
        if value <= best or abs(cell_latitude - latitude) > reach:
            continue
        cell = math.radians(cell_latitude)
        cosine = sin_lat * math.sin(cell) + cos_lat * math.cos(cell) * math.cos(
            math.radians(cell_longitude - longitude)
        )
        distance = math.degrees(math.acos(max(-1.0, min(1.0, cosine)))) * _KM_PER_DEGREE
        weight = (VIEWING_DISTANCE_KM - distance) / (VIEWING_DISTANCE_KM - _OVERHEAD_KM)
        best = max(best, value * min(1.0, weight))
    return round(best, 1)


def boundary_latitude(kp_index: float) -> float:
    """Geomagnetic latitude the aurora reaches overhead at this Kp index."""
    return _BOUNDARY_KP0 - _BOUNDARY_PER_KP * kp_index


def level_from_probability(probability: float) -> str:
    """Translate the local OVATION probability into a level."""
    for threshold, level in _PROBABILITY_LEVELS:
        if probability >= threshold:
            return level
    return AURORA_CHANCE_NONE


def _solar_time(moment: datetime, longitude: float) -> datetime:
    """Return the mean solar time of a longitude as a naive datetime."""
    return moment.astimezone(UTC).replace(tzinfo=None) + timedelta(hours=longitude / 15)


def effective_kp(kp_index: float, moment: datetime, longitude: float) -> float:
    """Reduce the Kp index by the distance of the oval at this time of day."""
    solar = _solar_time(moment, longitude)
    angle = (solar.hour + solar.minute / 60) / 24 * 2 * math.pi
    return kp_index - _NIGHT_SIDE_SHIFT * (1 - math.cos(angle)) / _BOUNDARY_PER_KP


def level_from_kp(
    geomagnetic_latitude: float, kp_index: float, effective: float | None = None
) -> str:
    """Translate a Kp index into a level for this geomagnetic latitude.

    ``effective`` positions the oval and defaults to midnight, when it is closest.
    """
    margin = abs(geomagnetic_latitude) - boundary_latitude(
        kp_index if effective is None else effective
    )
    if margin < -_HORIZON_MARGIN:
        return AURORA_CHANCE_NONE
    if margin < 0:
        return AURORA_CHANCE_LOW
    if kp_index >= _KP_HIGH and _INSIDE_MARGIN <= margin <= _POLAR_CAP_MARGIN:
        return AURORA_CHANCE_HIGH
    return AURORA_CHANCE_MODERATE


def limit_by_sky(
    level: str, sun_elevation: float, cloud_cover: float | None
) -> tuple[str, str | None]:
    """Lower a level by daylight and clouds, naming the stronger obstacle."""
    if level == AURORA_CHANCE_NONE:
        return level, None
    if sun_elevation > _SUN_DARK_ENOUGH:
        return AURORA_CHANCE_NONE, LIMIT_DAYLIGHT

    twilight = 1 if sun_elevation > _SUN_FULLY_DARK else 0
    clouds = 0
    if cloud_cover is not None:
        clouds = (cloud_cover >= _CLOUDS_BROKEN) + (cloud_cover >= _CLOUDS_OVERCAST)
    if not twilight and not clouds:
        return level, None

    index = max(0, AURORA_CHANCE_LEVELS.index(level) - twilight - clouds)
    return (
        AURORA_CHANCE_LEVELS[index],
        LIMIT_CLOUDS if clouds >= twilight else LIMIT_TWILIGHT,
    )


def _kp_at(forecast: Sequence[KpForecast], moment: datetime) -> float | None:
    """Return the forecast Kp index of the three hour block around a moment."""
    for block in forecast:
        if block.start <= moment < block.start + KP_INTERVAL:
            return block.kp_index
    return None


def _hour(moment: datetime) -> datetime:
    """Return the full UTC hour a moment belongs to."""
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def _cloud_forecast(hourly: Iterable[Mapping[str, Any]]) -> dict[datetime, float]:
    """Index the hourly cloud cover by UTC hour."""
    return {
        _hour(stamp): float(cover)
        for entry in hourly
        if (stamp := entry.get("datetime")) is not None
        and (cover := entry.get("cloud_coverage")) is not None
    }


def forecast_nights(
    now: datetime,
    latitude: float,
    longitude: float,
    geomagnetic_latitude: float,
    kp_forecast: Sequence[KpForecast],
    clouds: Mapping[datetime, float],
) -> list[AuroraNight]:
    """Find the best moment of the current and the next nights.

    A night runs from solar noon to solar noon and is named after the date of
    its evening. That also splits the polar night into sensible parts.
    """
    if not kp_forecast:
        return []

    observer = Observer(latitude, longitude, 0)
    end = max(block.start for block in kp_forecast) + KP_INTERVAL
    moment = _hour(now) + (_STEP if now.minute >= 30 else timedelta())

    nights: dict[date, list[tuple[datetime, float, float]]] = {}
    while moment < end:
        kp_index = _kp_at(kp_forecast, moment)
        if kp_index is not None:
            evening = (_solar_time(moment, longitude) - timedelta(hours=12)).date()
            steps = nights.setdefault(evening, [])
            sun = elevation(observer, moment)
            if sun <= _SUN_DARK_ENOUGH:
                steps.append((moment, sun, kp_index))
        moment += _STEP

    # Once it is light, the past night is over and "tonight" is the next one.
    first = next(iter(nights), None)
    if (
        first is not None
        and not nights[first]
        and first < _solar_time(now, longitude).date()
    ):
        del nights[first]
    # The forecast ends in the middle of the last night.
    covered = _solar_time(end, longitude) - _REQUIRED_COVERAGE
    for evening in list(nights)[1:]:
        if covered.date() <= evening:
            del nights[evening]

    result: list[AuroraNight] = []
    for evening, steps in list(nights.items())[:MAX_NIGHTS]:
        if not steps:
            result.append(
                AuroraNight(
                    day=evening, chance=AURORA_CHANCE_NONE, limited_by=LIMIT_DAYLIGHT
                )
            )
            continue

        best: AuroraNight | None = None
        best_rank: tuple[int, float, float] | None = None
        for moment, sun, kp_index in steps:
            cover = clouds.get(_hour(moment))
            effective = effective_kp(kp_index, moment, longitude)
            chance, limited_by = limit_by_sky(
                level_from_kp(geomagnetic_latitude, kp_index, effective), sun, cover
            )
            # Prefer the level, then the closest oval, then the darkest moment.
            rank = (AURORA_CHANCE_LEVELS.index(chance), effective, -sun)
            if best_rank is None or rank > best_rank:
                best_rank = rank
                best = AuroraNight(
                    day=evening,
                    chance=chance,
                    limited_by=limited_by,
                    best_time=moment if chance != AURORA_CHANCE_NONE else None,
                    kp_index=kp_index,
                    cloud_cover=cover,
                    dark_from=steps[0][0],
                    dark_until=steps[-1][0] + _STEP,
                )
        if best is not None:
            result.append(best)
    return result


def estimate(
    activity: AuroraActivity,
    latitude: float,
    longitude: float,
    grid: GeomagneticGrid | None,
    weather: WeatherData | None,
    now: datetime,
) -> AuroraInfo:
    """Combine the global activity with the sky above the traveller."""
    magnetic = grid.latitude(latitude, longitude) if grid else latitude

    probability = None
    if activity.nowcast is not None and (
        activity.nowcast_at is None or now - activity.nowcast_at <= _NOWCAST_MAX_AGE
    ):
        probability = visible_probability(activity.nowcast, latitude, longitude)
    level = (
        level_from_probability(probability)
        if probability is not None
        else level_from_kp(
            magnetic,
            activity.kp_index,
            effective_kp(activity.kp_index, now, longitude),
        )
    )

    cloud_cover = weather.current.get("cloud_cover") if weather else None
    sun = elevation(Observer(latitude, longitude, 0), now)
    chance, limited_by = limit_by_sky(level, sun, cloud_cover)

    boundary = boundary_latitude(activity.kp_index)
    return AuroraInfo(
        activity=activity,
        chance=chance,
        activity_level=level,
        limited_by=limited_by,
        probability=probability,
        geomagnetic_latitude=round(magnetic, 1),
        min_latitude=(
            grid.geographic_latitude(boundary, longitude, southern=latitude < 0)
            if grid
            else round(boundary, 1)
        ),
        is_dark=sun <= _SUN_DARK_ENOUGH,
        cloud_cover=cloud_cover,
        nights=forecast_nights(
            now,
            latitude,
            longitude,
            magnetic,
            activity.kp_forecast,
            _cloud_forecast(weather.hourly) if weather else {},
        ),
    )
