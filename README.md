<div align="center">

<img src="custom_components/vacation_mode/brand/icon.png" alt="Vacation Mode" width="120">

<h1>Vacation Mode</h1>

<p><em>Travel context for Home Assistant, straight from where your people are.</em></p>

<p>
  <a href="https://github.com/olzeug/ha-vacation-mode/actions/workflows/ci.yml"><img src="https://github.com/olzeug/ha-vacation-mode/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/olzeug/ha-vacation-mode/actions/workflows/validate.yml"><img src="https://github.com/olzeug/ha-vacation-mode/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"></a>
</p>

</div>

**Vacation Mode** is a Home Assistant integration that follows a `person` or
`device_tracker` entity and turns their current location into rich travel
context: weather, snow, elevation, air quality, sea conditions, aurora
(northern lights), public holidays, exchange rates, official travel advisories,
earthquakes and country facts such as emergency numbers, plug types and tap
water safety.

Every data source is free and requires **no API key or account**. The
integration is fully translated into English and German.

## Screenshots

### Custom Lovelace Card

<p align="center">
  <img src="images/card-overview-light.png" alt="Overview card — Light theme (Phuket, Thailand)" width="45%">
  <img src="images/card-overview-dark.png" alt="Overview card — Dark theme (Tromsø, Norway)" width="45%">
</p>
<p align="center">
  <em><code>overview</code> preset in Light and Dark theme, adapting automatically to your Home Assistant theme.</em>
</p>
<p align="center">
  <img src="images/card-weather.png" alt="Weather & Nature card (Tromsø, Norway)" width="45%">
  <img src="images/card-details.png" alt="Country Facts & Essentials card (Tokyo, Japan)" width="45%">
</p>
<p align="center">
  <em><code>weather</code> preset (left) and <code>details</code> preset (right).</em>
</p>
<p align="center">
  <img src="images/card-alerts.png" alt="Safety & Status card (Reykjavík, Iceland)" width="45%">
</p>
<p align="center">
  <em><code>alerts</code> preset showing travel advisories, earthquakes, aurora chance and snow depth.</em>
</p>

### Setup & Entities

<p align="center">
  <img src="images/config-flow-person.png" alt="Config flow: choose the tracked person" width="45%">
  <img src="images/config-flow-modules.png" alt="Config flow: enable modules" width="45%">
</p>
<p align="center">
  <em>Setup steps 1 and 2: pick the person or device tracker to follow, then choose which modules to enable.</em>
</p>
<p align="center">
  <img src="images/entities-overview.png" alt="Entities created for a traveller" width="45%">
</p>
<p align="center">
  <em>Some of the entities the integration creates for each tracked traveller.</em>
</p>

## Highlights

- **Zero setup cost** — no API keys, no accounts, no cost. Point it at a
  `person` and go.
- **Weather & air quality** — current conditions plus a 7 day forecast, UV
  index, pollen, sunrise/sunset. The weather entity and the local time sensor
  both rename themselves to the current destination (e.g. *Weather Phuket*,
  *Local time Phuket*).
- **Official travel advisories** — advisory level, summary and a link to the
  source article from either the German Federal Foreign Office (*Auswärtiges
  Amt*, German text) or the UK Foreign, Commonwealth & Development Office
  (FCDO, English text). Choose your preferred source during setup or in the
  integration options.
- **Country facts** — emergency numbers, plug types, mains voltage and tap
  water safety for 245 countries, bundled with the integration.
- **Efficient by design** — reverse geocoding only runs on relevant movement,
  never on every poll, respecting the Nominatim usage policy.
- **Privacy by design** — raw GPS coordinates never leave Home Assistant.
  Each outbound API call rounds coordinates to the coarsest precision that
  still produces accurate results (see [Privacy](#privacy)).
- **Modular** — enable only the modules you need; a disabled module creates no
  entities and is never queried.

## Installation

### HACS (custom repository)

1. Open **HACS → Integrations**.
2. Use the overflow menu (⋮) in the top right and choose **Custom repositories**.
3. Add `https://github.com/olzeug/ha-vacation-mode` with the category
   **Integration**, then click **Add**.
4. Search for **Vacation Mode**, open it and click **Download**.
5. Restart Home Assistant.
6. Go to **Settings → Devices & Services → Add Integration** and search for
   **Vacation Mode**.

### Manual

1. Download the latest `vacation_mode.zip` from the
   [releases page](https://github.com/olzeug/ha-vacation-mode/releases), or copy
   the folder from a checkout of this repository.
2. Place the contents so that the result looks like this:

   ```text
   <config>/custom_components/vacation_mode/__init__.py
   <config>/custom_components/vacation_mode/manifest.json
   ...
   ```

3. Restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration** and search for
   **Vacation Mode**.

## Configuration

The config flow has two steps:

1. **Person** — the `person` or `device_tracker` entity to follow, and your
   home currency (ISO 4217, default `EUR`).
2. **Modules** — one checkbox per module, plus the travel advisory source
   (`Auswärtiges Amt` in German or `UK FCDO` in English). A disabled module is
   never queried and creates no entities.

Everything except the tracked person can be changed later through
**Configure** on the integration entry.

## What it creates

Entity IDs are prefixed with the device name, e.g.
`sensor.vacation_mode_traveller_maximum_temperature_today`.

<details>
<summary>Full entity reference</summary>

Current temperature, apparent temperature, humidity, pressure, wind speed
and UV index are available as attributes on the `weather.*` entity.

| Entity | Module | Source |
| --- | --- | --- |
| `weather.*` (current + 7 day daily and hourly forecast) | Weather | Open-Meteo |
| `sensor.*_maximum_temperature_today`, `_precipitation` | Weather | Open-Meteo |
| `sensor.*_snow_depth` (`snowfall` and `snowfall_sum_today` in the attributes) | Weather | Open-Meteo |
| `sensor.*_elevation` | Weather | Open-Meteo |
| `sensor.*_sunrise`, `_sunset`, `_time_difference` | Weather | Open-Meteo |
| `sensor.*_local_time` (`HH:MM` at the destination, updated every minute) | Weather | Open-Meteo |
| `sensor.*_air_quality_index`, `_pm2_5`, `_pm10`, `_ozone`¹, `_nitrogen_dioxide`¹ | Air quality | Open-Meteo Air Quality |
| `sensor.*_pollen` (highest of six pollen types, all in the attributes) | Air quality | Open-Meteo Air Quality |
| `sensor.*_water_temperature`, `_wave_height` (wave & swell period/direction in the attributes) | Marine | Open-Meteo Marine |
| `sensor.*_country` (city, region and coordinates in the attributes) | always on | Nominatim |
| `sensor.*_distance_from_home` | always on | `zone.home`, no network access |
| `sensor.*_trip_duration` (days away from home; persisted across restarts) | always on | local state, no network access |
| `sensor.*_next_public_holiday` (date, days until in the attributes) | Holidays | Nager.Date |
| `sensor.*_next_public_holiday_date` | Holidays | Nager.Date |
| `binary_sensor.*_public_holiday_today` | Holidays | Nager.Date |
| `sensor.*_exchange_rate` | Currency | ExchangeRate-API |
| `sensor.*_travel_advisory`, `binary_sensor.*_travel_warning` (summary and link in the attributes)² | Travel advisory | Auswärtiges Amt / UK FCDO |
| `sensor.*_earthquakes_7_days` (strongest event is `events[0]` in the attributes) | Earthquakes | USGS |
| `sensor.*_aurora_kp_index`, `_aurora_chance` (`min_latitude`, `observed_at`, `cloud_cover` in the attributes) | Aurora | NOAA SWPC |
| `sensor.*_emergency_number`, `_plug_type`, `binary_sensor.*_tap_water` | Country facts | bundled data file |

¹ Disabled by default, enable it in the entity settings if you need it.

² Entity names and advisory state labels are translated into English and German.
The advisory text attributes (`title`, `country`, `summary`, `last_changes`) and
the linked source page are in the language of the selected source: German for
Auswärtiges Amt, English for UK FCDO.

Marine data only exists near a coast; inland the module simply reports no
data instead of failing.

</details>

## Actions

### `vacation_mode.refresh`

Fetches every enabled source again, ignoring the cached results and their
TTLs — useful when a value went unavailable and you do not want to wait for
the next poll or cache expiry.

```yaml
action: vacation_mode.refresh
target:
  device_id: 1a2b3c4d5e6f7890abcdef1234567890
```

Without a target every loaded Vacation Mode entry is refreshed. Because the
action also re-runs reverse geocoding, do not call it on a schedule — that is
what the 30 minute poll is for.

## How polling works

- The coordinator polls every 30 minutes.
- It additionally listens to the tracked person. Movement below **10 km**
  only recomputes the distance from home; beyond that a full refresh is
  requested.
- Reverse geocoding runs once per relevant location change, never per poll,
  to stay within the
  [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)
  (max. 1 request per second, identifying `User-Agent`).
- Holidays, exchange rate and travel advisory are cached per country.
- A failing source is logged once at `WARNING` level (repeated failures stay
  at `DEBUG` until the source recovers, which logs at `INFO`). Cached data is
  kept if available — on travel advisory entities this sets `stale: true` and
  `source_error` in the attributes; otherwise the affected entities become
  `unavailable`. The rest of the integration stays unaffected. The update only
  fails outright when the tracked person has no coordinates at all.

## Privacy

Because this integration tracks a `person` or `device_tracker`, **data
minimization** is built in: exact GPS coordinates (typically 5–6 decimal
places, accurate to ~0.1–1 m) never leave your Home Assistant instance. Every
outbound request only includes the coarsest location information that the
corresponding API actually needs:

| Source | Location data sent | Approx. accuracy | Why |
| --- | --- | --- | --- |
| Nominatim (OpenStreetMap) | Rounded to **2 decimals** (`zoom=10`) | ~1.1 km | Accurate city, region (`ISO 3166-2`) and country border resolution without revealing a street or home address |
| Open-Meteo (Weather) | Rounded to **2 decimals** | ~1.1 km | Matches weather model grid and elevation resolution |
| Open-Meteo (Marine) | Rounded to **2 decimals** | ~1.1 km | Keeps coastal vs. inland detection reliable |
| Open-Meteo (Air Quality) | Rounded to **1 decimal** | ~11 km | Matches regional air quality and pollen model grids |
| USGS (Earthquakes) | Rounded to **1 decimal** | ~11 km | Negligible compared to the 500 km search radius |
| Nager.Date (Holidays) | Country code only (no coordinates) | Country | Public holidays depend only on country and region |
| ExchangeRate-API | Currency code only (no coordinates) | — | Exchange rates are independent of exact position |
| Auswärtiges Amt / UK FCDO | None / country slug | Country | Travel advisories are country-level |
| NOAA SWPC (Aurora) | None (global K-index) | — | Visibility chance is computed **locally** |
| Country facts, distance home, trip duration | None (offline) | — | Computed or loaded **locally** from bundled data |

*(Distances above are at the equator; east–west resolution is even coarser at
higher latitudes — e.g. 2 decimals is roughly 0.7 km at 50°N, 1 decimal roughly
7 km.)*

Additional privacy measures:

- **Local accuracy preserved** — exact coordinates remain inside Home Assistant
  so local calculations such as `distance_from_home` and earthquake distances
  stay accurate.
- **No unnecessary requests** — disabled modules are never queried, and reverse
  geocoding is skipped until the tracked person moves more than **10 km**.
- **Diagnostics redaction** — Home Assistant diagnostics downloads automatically
  redact `latitude`, `longitude`, `city`, `state`, `display_name`, `location`
  and `place`.

The precision constants are defined centrally in
[`custom_components/vacation_mode/const.py`](custom_components/vacation_mode/const.py)
(`COORD_PRECISION_*`).

## Data sources

| Source | Used for | Terms |
| --- | --- | --- |
| [Open-Meteo](https://open-meteo.com/) | Weather, air quality, pollen, marine | CC BY 4.0, free for non-commercial use |
| [Nominatim / OpenStreetMap](https://nominatim.org/) | Country and city of the current position | ODbL, © OpenStreetMap contributors |
| [Nager.Date](https://date.nager.at/) | Public holidays | free, ~110 countries |
| [ExchangeRate-API](https://www.exchangerate-api.com/docs/free) | Exchange rates | free, no key, ~160 currencies |
| [Auswärtiges Amt](https://www.auswaertiges-amt.de/de/ReiseUndSicherheit/reise-und-sicherheitshinweise) | Travel advisories (German, default) | German Federal Foreign Office open data |
| [UK FCDO](https://www.gov.uk/foreign-travel-advice) | Travel advisories (English, selectable) | Open Government Licence (GOV.UK Content API) |
| [USGS](https://earthquake.usgs.gov/fdsnws/event/1/) | Earthquakes within 500 km, last 7 days | public domain |
| [NOAA SWPC](https://www.swpc.noaa.gov/products/planetary-k-index) | Planetary K-index for aurora visibility estimate | public domain |

`custom_components/vacation_mode/data/countries.yaml` bundles emergency
numbers, plug types, mains voltage and a tap water rating for 245 countries
and territories, generated by `scripts/update_countries.py`. See
[Contributing](#contributing) if you want to correct an entry.

## Development

No Home Assistant installation or container is needed —
`pytest-homeassistant-custom-component` brings its own Home Assistant.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest -q
```

With coverage, exactly as CI runs it:

```bash
.venv/bin/pytest --cov=custom_components.vacation_mode --cov-report=term-missing -q
```

Linting and formatting:

```bash
.venv/bin/pip install ruff
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Every HTTP call is mocked with `aioresponses`; the test suite never touches a
real API.

## Contributing

Pull requests are welcome, in particular corrections to the bundled country
data. Fix hand-reviewed values in the `EMERGENCY` and `TAP_WATER` dictionaries
inside `scripts/update_countries.py` — not in the generated YAML — then run:

```bash
python scripts/update_countries.py
```

This re-downloads the country list, emergency numbers, mains electricity data
and the World Bank drinking water indicator, and rewrites
`custom_components/vacation_mode/data/countries.yaml`. Overrides are kept
minimal — most values come straight from the upstream sources, with only a
small set of fixes for wrong or missing upstream entries. Note that
`tap_water` is a coarse, country-level hint, not a guarantee for a specific
tap.

## Disclaimer

All data shown by this integration — including emergency numbers, tap water
safety ratings, plug types, voltages, weather, earthquakes and travel
advisories — comes from third-party public sources and is provided **"as is"
without any warranty or guarantee** of accuracy, completeness or timeliness.

Do not rely solely on this integration for safety-critical decisions; in an
emergency or when planning travel, always verify emergency numbers, tap water
drinkability and official travel advisories directly with local or official
authorities.

## License

Released under the [MIT License](LICENSE).
