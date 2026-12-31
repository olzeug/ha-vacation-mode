<div align="center">

<img src="custom_components/vacation_mode/brand/icon.png" alt="" width="112">

<h1>Vacation Mode</h1>

<p><strong>Travel context for Home Assistant, based on where your people actually are.</strong></p>

<p>
  <a href="https://github.com/olzeug/ha-vacation-mode/actions/workflows/ci.yml"><img src="https://github.com/olzeug/ha-vacation-mode/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/olzeug/ha-vacation-mode/actions/workflows/validate.yml"><img src="https://github.com/olzeug/ha-vacation-mode/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"></a>
</p>

<p>
  <a href="#installation">Installation</a> ·
  <a href="#dashboard-card">Dashboard card</a> ·
  <a href="#entities">Entities</a> ·
  <a href="#events-and-actions">Events &amp; actions</a> ·
  <a href="#privacy">Privacy</a>
</p>

<img src="images/cards-themes.png" alt="Vacation Mode card in light theme showing Phuket and in dark theme showing Tromsø" width="760">

</div>

Vacation Mode follows a `person` or `device_tracker` entity and turns its
current location into travel context: weather, sea and snow conditions, travel
advisories, natural hazards, public holidays, exchange rates and practical
country facts.

- **No API keys, no accounts.** Every data source is free to use.
- **Privacy first.** Exact GPS coordinates never leave Home Assistant.
- **Modular.** A disabled module creates no entities and is never queried.
- **Ready to use.** Includes a dashboard card with a visual editor.
- **Bilingual.** Fully translated into English and German.

## Features

| | Module | What you get |
| :-: | --- | --- |
| 🌤️ | **Weather** | Current conditions, hourly and 7 day forecast, UV index, sunrise, sunset, local time, snow |
| 🌿 | **Air quality** | European air quality index, particulates and pollen |
| 🌊 | **Sea** | Water temperature, waves and tides near the coast |
| 🛂 | **Travel advisory** | Level, summary and source link from the German Federal Foreign Office or the UK FCDO |
| 🌍 | **Hazards** | Earthquakes, storms, floods, volcanoes and wildfires, also shown on the map |
| 🌌 | **Aurora** | Chance to see the northern or southern lights, now and in the coming nights |
| 📅 | **Holidays** | Holiday calendar of the destination |
| 💱 | **Currency** | Exchange rate to your home currency and a local converter action |
| 🔌 | **Country facts** | Emergency numbers, calling code, capital, languages, plug types, mains voltage and tap water safety for 245 countries |

Country, distance from home and trip duration are always available.

## Installation

### HACS (recommended)

[![Open the repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=olzeug&repository=ha-vacation-mode&category=integration)

Or add it by hand:

1. In **HACS**, open the menu (⋮) and choose **Custom repositories**.
2. Add `https://github.com/olzeug/ha-vacation-mode` with the type **Integration**.
3. Download **Vacation Mode** and restart Home Assistant.

<details>
<summary>Manual installation</summary>

1. Download `vacation_mode.zip` from the
   [releases page](https://github.com/olzeug/ha-vacation-mode/releases).
2. Extract it so that `<config>/custom_components/vacation_mode/manifest.json`
   exists.
3. Restart Home Assistant.

</details>

## Configuration

Go to **Settings → Devices & services → Add integration** and search for
**Vacation Mode**. Setup takes two steps:

1. **Person:** the `person` or `device_tracker` to follow, and your home
   currency (ISO 4217, default `EUR`).
2. **Modules:** switch on what you need and choose the travel advisory source.

Everything except the tracked person can be changed later with **Configure**.
Add the integration once per traveller.

## Dashboard card

The integration registers its card automatically. Add it from the card picker
(**Vacation Mode**) and configure it in the visual editor, or use YAML:

```yaml
type: custom:vacation-mode-card
preset: overview # overview, weather, details, alerts or empty
```

A preset is only a starting point: header, alert rows, chips, range bars and
grid can each be customised.

<p align="center">
  <img src="images/cards-presets.png" alt="Card presets: weather in Sydney, country details in Tokyo and alerts in Reykjavík" width="100%">
</p>
<p align="center"><sub><code>weather</code> · <code>details</code> · <code>alerts</code> (slightly customised, shown with sample data)</sub></p>

## Entities

Each traveller becomes one device. Entity IDs are prefixed with its name, for
example `sensor.vacation_mode_traveller_maximum_temperature_today`.

<details>
<summary><b>Full entity reference</b></summary>

<br>

| Entity | Module |
| --- | --- |
| `sensor.*_country`, `_distance_from_home`, `_trip_duration` | always on |
| `weather.*` (current, hourly and daily forecast) | Weather |
| `sensor.*_maximum_temperature_today`, `_precipitation`, `_snow_depth`, `_elevation`¹ | Weather |
| `sensor.*_sunrise`, `_sunset`, `_local_time`, `_time_difference`¹ | Weather |
| `sensor.*_air_quality_index`, `_pollen`, `_pm2_5`¹, `_pm10`¹, `_ozone`¹, `_nitrogen_dioxide`¹ | Air quality |
| `sensor.*_water_temperature`, `_wave_height`, `_tide`, `_sea_level`¹, `_next_high_tide`¹, `_next_low_tide`¹ | Sea |
| `calendar.*_public_holidays` | Holidays |
| `sensor.*_next_public_holiday`, `_next_public_holiday_date`¹ | Holidays |
| `binary_sensor.*_public_holiday_today` | Holidays |
| `sensor.*_exchange_rate` | Currency |
| `sensor.*_travel_advisory`, `binary_sensor.*_travel_warning`² | Travel advisory |
| `sensor.*_earthquakes_7_days` | Earthquakes |
| `geo_location.*` (one map marker per event) | Earthquakes, natural events |
| `sensor.*_aurora_chance`, `_aurora_tonight`, `_aurora_kp_index`¹, `_aurora_probability`¹ | Aurora |
| `sensor.*_emergency_number`, `_plug_type`¹, `binary_sensor.*_tap_water` | Country facts |
| Attributes of `sensor.*_country`: `calling_code`, `capital`, `languages`, `plugs`, `voltage`, `frequency` | Country facts |
| `event.*_country_changed` | always on |
| `event.*_new_warning` | Travel advisory, earthquakes or natural events |

¹ Disabled by default. Enable it on the device page.<br>
² The advisory text is in the language of the selected source.

Tides are derived from an ocean model and are **not suitable for navigation**.
Inland, the sea entities are simply unavailable.

</details>

## Events and actions

Two event entities make automations easy: `country_changed` fires at a border
crossing, `new_warning` fires for a new or stricter travel advisory, a relevant
earthquake or a natural event.

```yaml
triggers:
  - trigger: state
    entity_id: event.vacation_mode_traveller_new_warning
actions:
  - action: notify.notify
    data:
      message: >
        New warning: {{ trigger.to_state.attributes.event_type }}
```

| Action | Purpose |
| --- | --- |
| `vacation_mode.refresh` | Fetch all enabled sources again, ignoring caches |
| `vacation_mode.convert_currency` | Convert an amount, calculated locally |
| `vacation_mode.get_tides` | Upcoming high and low tides and hourly sea level |
| `vacation_mode.get_aurora_forecast` | Aurora chance for the coming nights |
| `vacation_mode.get_country_info` | Emergency numbers, plugs and more for any country, offline |

All actions except `refresh` return response data:

```yaml
action: vacation_mode.convert_currency
data:
  amount: 250
  from_currency: THB
  to_currency: EUR
response_variable: converted
```

Avoid calling `refresh` on a schedule. Regular polling already takes care of it.

## How updates work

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

The integration tracks a person, so **data minimisation** is built in: exact GPS coordinates (typically 5–6 decimal
places, accurate to ~0.1–1 m) never leave your Home Assistant instance. Every
outbound request only includes the coarsest location information that the
corresponding API actually needs:

| Source | Location data sent | Approx. accuracy | Why |
| --- | --- | --- | --- |
| Nominatim (OpenStreetMap) | Rounded to **2 decimals** (`zoom=10`) | ~1.1 km | Accurate city, region (`ISO 3166-2`) and country border resolution without revealing a street or home address |
| Open-Meteo (Weather) | Rounded to **2 decimals** | ~1.1 km | Matches weather model grid and elevation resolution |
| Open-Meteo (Marine) | Rounded to **2 decimals** | ~1.1 km | Keeps coastal vs. inland detection reliable |
| Open-Meteo (Air Quality) | Rounded to **1 decimal** | ~11 km | Matches regional air quality and pollen model grids |
| USGS, GDACS (Hazards) | None (global feeds) | — | Distances are filtered **locally** |
| Nager.Date (Holidays) | Country code only (no coordinates) | Country | Public holidays depend only on country and region |
| ExchangeRate-API | Currency code only (no coordinates) | — | Exchange rates are independent of exact position |
| Auswärtiges Amt / UK FCDO | None / country slug | Country | Travel advisories are country-level |
| NOAA SWPC (Aurora) | None (global data) | — | Visibility chance is computed **locally** |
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
| [NOAA SWPC](https://www.swpc.noaa.gov/products/planetary-k-index) | Kp index, Kp forecast and aurora probability | public domain |
| [GDACS](https://www.gdacs.org/) | Storms, floods, volcanoes, wildfires and droughts within 1000 km | free, attribution required |

`custom_components/vacation_mode/data/countries.yaml` bundles emergency
numbers, calling codes, capitals and languages (German names from
[Wikidata](https://www.wikidata.org/)), plug types, mains voltage and a tap water rating for 245 countries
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
