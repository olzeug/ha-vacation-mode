/*
 * Vacation Mode — Custom Lovelace Cards
 * Modern, plant-card-inspired thematic cards for Home Assistant.
 * Zero build step, zero external dependencies.
 * Every displayed value opens Home Assistant's native more-info dialog.
 * Full visual UI configuration via getConfigElement() (no YAML required).
 */

(() => {
  const CARD_VERSION = "1.0.0";
  const PLATFORM_DOMAIN = "vacation_mode";
  const MANUFACTURER = "Vacation Mode";

  console.info(
    `%c VACATION-MODE-CARDS %c v${CARD_VERSION} `,
    "color:#fff;background:#1e88e5;font-weight:700;padding:2px 6px;border-radius:4px 0 0 4px;",
    "color:#1e88e5;background:#e8f4fd;font-weight:600;padding:2px 6px;border-radius:0 4px 4px 0;"
  );

  /* ------------------------------------------------------------------ *
   *  Translations (DE / EN)                                            *
   * ------------------------------------------------------------------ */

  const I18N = {
    de: {
      overview: "Übersicht",
      status: "Sicherheit & Hinweise",
      weather: "Wetter & Klima",
      facts: "Länderinfos & Alltag",
      nature: "Meer, Berge & Polarlichter",
      no_device: "Kein Urlaubsmodus-Gerät gefunden",
      no_device_hint: "Öffne den Karten-Editor und wähle ein Urlaubsmodus-Profil oder eine Länder-Entität aus.",
      away_days: (n) => (n === 1 ? "1 Tag unterwegs" : `${n} Tage unterwegs`),
      at_home: "Zu Hause",
      from_home: "von zu Hause",
      local_time: "Ortszeit",
      time_diff: "Zeitverschiebung",
      temperature: "Temperatur",
      temp_max: "Max heute",
      feels_like: "Gefühlt",
      humidity: "Luftfeuchte",
      wind: "Wind",
      pressure: "Luftdruck",
      precipitation: "Niederschlag",
      uv_index: "UV-Index",
      air_quality: "Luftqualität",
      pollen: "Pollenflug",
      pm25: "Feinstaub PM2.5",
      pm10: "Feinstaub PM10",
      water_temp: "Wassertemperatur",
      wave_height: "Wellenhöhe",
      tide: "Gezeiten",
      tide_high: "Hochwasser",
      tide_low: "Niedrigwasser",
      tide_states: { rising: "steigend", falling: "fallend" },
      snow_depth: "Schneehöhe",
      snowfall_today: "Schneefall heute",
      elevation: "Höhe ü. M.",
      sunrise: "Sonnenaufgang",
      sunset: "Sonnenuntergang",
      emergency: "Notrufnummer",
      police: "Polizei",
      ambulance: "Rettung",
      fire: "Feuerwehr",
      plug_type: "Steckertyp",
      calling_code: "Vorwahl",
      capital: "Hauptstadt",
      languages: "Sprachen",
      tap_water: "Leitungswasser",
      tap_water_safe: "Trinkbar",
      tap_water_unsafe: "Kein Trinkwasser",
      tap_water_caution: "Vorsicht",
      exchange_rate: "Wechselkurs",
      next_holiday: "Nächster Feiertag",
      holiday_today: "Heute Feiertag",
      no_holiday: "Kein Feiertag heute",
      in_days: (d) => (d === 0 ? "Heute" : d === 1 ? "Morgen" : `In ${d} Tagen`),
      nationwide: "Landesweit",
      regional: "Regional",
      distance: "Entfernung",
      trip_duration: "Reisedauer",
      country: "Land",
      travel_advisory: "Sicherheitshinweis",
      travel_warning: "Reisewarnung",
      earthquakes: "Erdbeben (7 Tage)",
      no_quakes: "Keine Erdbeben registriert",
      strongest: "Stärkstes",
      all_calm: "Alles ruhig",
      all_calm_desc: "Keine Reisewarnung und keine besonderen Hinweise aktiv.",
      no_warning: "Kein Hinweis",
      warning_active: (n) => (n === 1 ? "1 Hinweis" : `${n} Hinweise`),
      open_source: "Offizielle Quelle öffnen",
      stale_data: "Zwischengespeichert",
      aurora_kp: "Polarlicht Kp-Index",
      aurora_chance: "Polarlicht-Chance",
      aurora_tonight: "Polarlicht heute Nacht",
      aurora_best_time: (time) => `am besten um ${time}`,
      aurora_limits: { daylight: "zu hell", twilight: "Dämmerung", clouds: "Wolken" },
      min_lat: "Ab Breite",
      clouds: "Bewölkung",
      conditions: {
        "clear-night": "Klare Nacht",
        cloudy: "Bewölkt",
        exceptional: "Ungewöhnlich",
        fog: "Nebel",
        hail: "Hagel",
        lightning: "Gewitter",
        "lightning-rainy": "Gewitter & Regen",
        partlycloudy: "Teilw. bewölkt",
        pouring: "Starkregen",
        rainy: "Regen",
        snowy: "Schnee",
        "snowy-rainy": "Schneeregen",
        sunny: "Sonnig",
        windy: "Windig",
        "windy-variant": "Windig",
      },
      advisory_levels: {
        none: "Kein Hinweis",
        situation_notice: "Lagehinweis",
        partial_travel_warning: "Teilreisewarnung",
        travel_warning: "Reisewarnung",
      },
      aurora_levels: {
        none: "Keine",
        low: "Gering",
        moderate: "Mittel",
        high: "Hoch",
      },
      aqi_levels: {
        good: "Gut",
        fair: "Ordentlich",
        moderate: "Mäßig",
        poor: "Schlecht",
        very_poor: "Sehr schlecht",
      },
      uv_levels: {
        low: "Niedrig",
        moderate: "Mäßig",
        high: "Hoch",
        very_high: "Sehr hoch",
        extreme: "Extrem",
      },
      editor: {
        device: "Urlaubsmodus-Profil (Gerät)",
        device_auto: "Automatisch (erstes gefundenes)",
        title: "Eigener Titel (optional)",
        subtitle: "Eigener Untertitel (optional)",
        language: "Sprache",
        lang_auto: "Automatisch (Home Assistant)",
        lang_de: "Deutsch",
        lang_en: "Englisch",
        accent: "Akzentfarbe",
        accent_ha: "HA-Theme",
        sections: "Anzeige-Optionen",
        view: "Ansicht / Zweck der Karte",
        view_overview: "Übersicht (Hero + Highlights)",
        view_weather: "Wetter & Natur",
        view_details: "Länderinfos & Reise",
        view_alerts: "Sicherheit & Hinweise",
        view_empty: "Leer (selbst zusammenstellen)",
        preset: "Vorlage",
        preset_helper: "Setzt passende Standardwerte. Danach lässt sich alles frei anpassen.",
        header_section: "Kopfzeile",
        avatar_type: "Links (Icon / Bild)",
        avatar_flag: "Landesflagge",
        avatar_icon_opt: "Eigenes Icon",
        avatar_entity_opt: "Entitätsbild",
        avatar_none: "Ausblenden",
        avatar_icon: "Icon",
        avatar_entity: "Entität",
        header_right_value: "Rechts oben (Zahl)",
        header_right_chip: "Rechts unten (Chip)",
        option_hidden: "— Ausblenden —",
        layout_sections: "Inhalte",
        section_rows: "Status- & Hinweiszeilen",
        section_rows_helper: "Blendet ruhige/0-Werte automatisch aus.",
        section_chips: "Schnell-Chips",
        section_chips_helper: "Kompakte Badges unter den Hinweiszeilen.",
        chips_only_relevant: "Nur relevante Chips anzeigen",
        chips_only_relevant_helper: "Versteckt ruhige/0-Werte in den Schnell-Chips.",
        section_bars: "Balkenanzeigen",
        section_bars_helper: "Immer sichtbar.",
        section_grid: "2-Spalten-Raster",
        section_grid_helper: "Immer sichtbar.",
        show_person_photo: "Personenfoto im Avatar anzeigen (falls vorhanden)",
        show_bars: "Balkenanzeigen (Range Bars) anzeigen",
        show_chips: "Schnell-Chips unten anzeigen",
        show_details: "Detail-Raster anzeigen",
        show_marine: "Meer & Wellen anzeigen (sobald verfügbar)",
        show_snow: "Schneehöhe anzeigen",
        show_empty: "Nicht verfügbare Einträge ausblenden",
        show_summary: "Kurztext bei Sicherheitshinweis anzeigen",
        show_temperature: "Temperatur",
        show_air_quality: "Luftqualität (AQI)",
        show_uv: "UV-Index",
        show_currency: "Wechselkurs",
        show_holidays: "Feiertage",
        show_distance: "Entfernung / Reisedauer",
        show_travel_advisory: "Sicherheitshinweis / Reisewarnung",
        show_earthquakes: "Erdbeben",
        show_tap_water: "Leitungswasser",
        show_aurora: "Polarlichter",
        show_sun: "Sonnenauf- & untergang",
        show_local_time: "Ortszeit & Zeitverschiebung",
        show_precipitation: "Niederschlag",
        show_pollen: "Pollenflug",
        show_elevation: "Höhe über dem Meeresspiegel",
        show_emergency: "Notrufnummer",
        show_plug_type: "Steckertyp & Spannung",
        show_calling_code: "Vorwahl",
        show_capital: "Hauptstadt",
        show_languages: "Sprachen",
        elements: "Was anzeigen? (Häkchen)",
        person_entity: "Person / Avatar-Entität (optional)",
        advanced: "Erweiterte Entitäts-Auswahl",
        advanced_hint: "Normalerweise automatisch über das Profil erkannt. Hier nur bei Bedarf überschreiben.",
        none_option: "— Automatisch —",
      },
    },
    en: {
      overview: "Overview",
      status: "Safety & Status",
      weather: "Weather & Climate",
      facts: "Country Facts & Essentials",
      nature: "Sea, Mountains & Aurora",
      no_device: "No Vacation Mode device found",
      no_device_hint: "Open the card editor and pick a Vacation Mode profile or country entity.",
      away_days: (n) => (n === 1 ? "1 day away" : `${n} days away`),
      at_home: "At home",
      from_home: "from home",
      local_time: "Local time",
      time_diff: "Time difference",
      temperature: "Temperature",
      temp_max: "High today",
      feels_like: "Feels like",
      humidity: "Humidity",
      wind: "Wind",
      pressure: "Pressure",
      precipitation: "Precipitation",
      uv_index: "UV Index",
      air_quality: "Air quality",
      pollen: "Pollen",
      pm25: "PM2.5",
      pm10: "PM10",
      water_temp: "Water temperature",
      wave_height: "Wave height",
      tide: "Tide",
      tide_high: "High tide",
      tide_low: "Low tide",
      tide_states: { rising: "rising", falling: "falling" },
      snow_depth: "Snow depth",
      snowfall_today: "Snowfall today",
      elevation: "Elevation",
      sunrise: "Sunrise",
      sunset: "Sunset",
      emergency: "Emergency number",
      police: "Police",
      ambulance: "Ambulance",
      fire: "Fire",
      plug_type: "Plug type",
      calling_code: "Calling code",
      capital: "Capital",
      languages: "Languages",
      tap_water: "Tap water",
      tap_water_safe: "Safe to drink",
      tap_water_unsafe: "Not drinkable",
      tap_water_caution: "Use caution",
      exchange_rate: "Exchange rate",
      next_holiday: "Next public holiday",
      holiday_today: "Holiday today",
      no_holiday: "No holiday today",
      in_days: (d) => (d === 0 ? "Today" : d === 1 ? "Tomorrow" : `In ${d} days`),
      nationwide: "Nationwide",
      regional: "Regional",
      distance: "Distance",
      trip_duration: "Trip duration",
      country: "Country",
      travel_advisory: "Travel advisory",
      travel_warning: "Travel warning",
      earthquakes: "Earthquakes (7 days)",
      no_quakes: "No earthquakes recorded",
      strongest: "Strongest",
      all_calm: "All clear",
      all_calm_desc: "No travel warning and no active alerts.",
      no_warning: "No advisory",
      warning_active: (n) => (n === 1 ? "1 alert" : `${n} alerts`),
      open_source: "Open official source",
      stale_data: "Cached",
      aurora_kp: "Aurora Kp index",
      aurora_chance: "Aurora chance",
      aurora_tonight: "Aurora tonight",
      aurora_best_time: (time) => `best at ${time}`,
      aurora_limits: { daylight: "too bright", twilight: "twilight", clouds: "clouds" },
      min_lat: "From lat",
      clouds: "Cloud cover",
      conditions: {
        "clear-night": "Clear night",
        cloudy: "Cloudy",
        exceptional: "Exceptional",
        fog: "Fog",
        hail: "Hail",
        lightning: "Thunderstorm",
        "lightning-rainy": "Thunderstorm & rain",
        partlycloudy: "Partly cloudy",
        pouring: "Pouring",
        rainy: "Rainy",
        snowy: "Snowy",
        "snowy-rainy": "Sleet",
        sunny: "Sunny",
        windy: "Windy",
        "windy-variant": "Windy",
      },
      advisory_levels: {
        none: "No advisory",
        situation_notice: "Situation notice",
        partial_travel_warning: "Partial travel warning",
        travel_warning: "Travel warning",
      },
      aurora_levels: {
        none: "None",
        low: "Low",
        moderate: "Moderate",
        high: "High",
      },
      aqi_levels: {
        good: "Good",
        fair: "Fair",
        moderate: "Moderate",
        poor: "Poor",
        very_poor: "Very poor",
      },
      uv_levels: {
        low: "Low",
        moderate: "Moderate",
        high: "High",
        very_high: "Very high",
        extreme: "Extreme",
      },
      editor: {
        device: "Vacation Mode profile (device)",
        device_auto: "Automatic (first found)",
        title: "Custom title (optional)",
        subtitle: "Custom subtitle (optional)",
        language: "Language",
        lang_auto: "Automatic (Home Assistant)",
        lang_de: "German",
        lang_en: "English",
        accent: "Accent color",
        accent_ha: "HA Theme",
        sections: "Display options",
        view: "Card view / main purpose",
        view_overview: "Overview (Hero + Highlights)",
        view_weather: "Weather & Nature",
        view_details: "Country Facts & Travel",
        view_alerts: "Safety & Alerts",
        view_empty: "Empty (build your own)",
        preset: "Preset",
        preset_helper: "Applies starter defaults. Everything can be customized afterwards.",
        header_section: "Header",
        avatar_type: "Left (icon / image)",
        avatar_flag: "Country flag",
        avatar_icon_opt: "Custom icon",
        avatar_entity_opt: "Entity picture",
        avatar_none: "Hidden",
        avatar_icon: "Icon",
        avatar_entity: "Entity",
        header_right_value: "Top right (number)",
        header_right_chip: "Bottom right (chip)",
        option_hidden: "— Hidden —",
        layout_sections: "Content",
        section_rows: "Status & alert rows",
        section_rows_helper: "Automatically hides calm/zero values.",
        section_chips: "Quick chips",
        section_chips_helper: "Compact badges below alert rows.",
        chips_only_relevant: "Only show relevant chips",
        chips_only_relevant_helper: "Hides calm/zero values in quick chips.",
        section_bars: "Range bars",
        section_bars_helper: "Always shown.",
        section_grid: "2-column grid",
        section_grid_helper: "Always shown.",
        show_person_photo: "Show person photo in avatar (if available)",
        show_bars: "Show segmented range bars",
        show_chips: "Show quick chips row",
        show_details: "Show detail grid",
        show_marine: "Show sea & waves (when available)",
        show_snow: "Show snow depth",
        show_empty: "Hide unavailable items",
        show_summary: "Show advisory summary excerpt",
        show_temperature: "Temperature",
        show_air_quality: "Air quality (AQI)",
        show_uv: "UV index",
        show_currency: "Exchange rate",
        show_holidays: "Public holidays",
        show_distance: "Distance / trip duration",
        show_travel_advisory: "Travel advisory / warning",
        show_earthquakes: "Earthquakes",
        show_tap_water: "Tap water",
        show_aurora: "Northern lights (aurora)",
        show_sun: "Sunrise & sunset",
        show_local_time: "Local time & time difference",
        show_precipitation: "Precipitation",
        show_pollen: "Pollen",
        show_elevation: "Elevation",
        show_emergency: "Emergency number",
        show_plug_type: "Plug type & voltage",
        show_calling_code: "Calling code",
        show_capital: "Capital",
        show_languages: "Languages",
        elements: "What to display (checkboxes)",
        person_entity: "Person / avatar entity (optional)",
        advanced: "Advanced entity overrides",
        advanced_hint: "Automatically discovered from the selected profile. Override only if needed.",
        none_option: "— Automatic —",
      },
    },
  };

  const ACCENT_PRESETS = [
    { key: "", color: "var(--primary-color, #1e88e5)", label: "HA" },
    { key: "#1e88e5", color: "#1e88e5", label: "Ocean" },
    { key: "#2e9e5b", color: "#2e9e5b", label: "Botanical" },
    { key: "#0089a7", color: "#0089a7", label: "Lagoon" },
    { key: "#e69500", color: "#e69500", label: "Sun" },
    { key: "#dc4a3d", color: "#dc4a3d", label: "Coral" },
    { key: "#6c5ce7", color: "#6c5ce7", label: "Aurora" },
  ];

  const ENTITY_KEYS = [
    "country",
    "distance_home",
    "trip_duration",
    "weather",
    "temperature_max",
    "precipitation",
    "snow_depth",
    "elevation",
    "sunrise",
    "sunset",
    "time_difference",
    "local_time",
    "air_quality_index",
    "pm2_5",
    "pm10",
    "pollen",
    "water_temperature",
    "wave_height",
    "tide",
    "next_holiday",
    "next_holiday_date",
    "holiday_today",
    "exchange_rate",
    "travel_advisory",
    "travel_warning",
    "earthquake_count",
    "aurora_kp",
    "aurora_chance",
    "aurora_tonight",
    "emergency_number",
    "calling_code",
    "capital",
    "languages",
    "plug_type",
    "tap_water",
  ];

  /* Matchers for prefix/object_id fallback when translation_key is absent */
  const ENTITY_MATCHERS = {
    country: { domain: "sensor", re: /(?:_|^)(country|land)$/i },
    distance_home: { domain: "sensor", re: /(distance_from_home|distance_home|entfernung_von_zu_hause)/i },
    trip_duration: { domain: "sensor", re: /(trip_duration|reisedauer)/i },
    weather: { domain: "weather", re: /.*/ },
    temperature_max: { domain: "sensor", re: /(maximum_temperature_today|temperature_max|hochsttemperatur_heute|h_chsttemperatur)/i },
    precipitation: { domain: "sensor", re: /(precipitation|niederschlag)/i },
    snow_depth: { domain: "sensor", re: /(snow_depth|schneehohe|schneeh_he)/i },
    elevation: { domain: "sensor", re: /(elevation|hohe_uber_dem_meeresspiegel|h_he_uber)/i },
    sunrise: { domain: "sensor", re: /(sunrise|sonnenaufgang)/i },
    sunset: { domain: "sensor", re: /(sunset|sonnenuntergang)/i },
    time_difference: { domain: "sensor", re: /(time_difference|zeitverschiebung)/i },
    local_time: { domain: "sensor", re: /(local_time|ortszeit)/i },
    air_quality_index: { domain: "sensor", re: /(air_quality_index|luftqualitatsindex|luftqualit_tsindex)/i },
    pm2_5: { domain: "sensor", re: /pm2_5/i },
    pm10: { domain: "sensor", re: /pm10/i },
    pollen: { domain: "sensor", re: /(pollen|pollenflug)/i },
    water_temperature: { domain: "sensor", re: /(water_temperature|wassertemperatur)/i },
    wave_height: { domain: "sensor", re: /(wave_height|wellenhohe|wellenh_he)/i },
    tide: { domain: "sensor", re: /(?:_|^)(tide|gezeiten)$/i },
    next_holiday_date: { domain: "sensor", re: /(next_public_holiday_date|next_holiday_date|datum_des_nachsten_feiertags|datum_des_n_chsten)/i },
    next_holiday: { domain: "sensor", re: /(next_public_holiday|next_holiday|nachster_feiertag|n_chster_feiertag)$/i },
    holiday_today: { domain: "binary_sensor", re: /(public_holiday_today|holiday_today|heute_feiertag)/i },
    exchange_rate: { domain: "sensor", re: /(exchange_rate|wechselkurs)/i },
    travel_advisory: { domain: "sensor", re: /(travel_advisory|sicherheitshinweis)/i },
    travel_warning: { domain: "binary_sensor", re: /(travel_warning|reisewarnung)/i },
    earthquake_count: { domain: "sensor", re: /(earthquakes_7_days|earthquake_count|erdbeben_7_tage|erdbeben)/i },
    aurora_kp: { domain: "sensor", re: /(aurora_kp_index|aurora_kp|polarlicht_kp)/i },
    aurora_chance: { domain: "sensor", re: /(aurora_chance|polarlicht_chance)/i },
    aurora_tonight: { domain: "sensor", re: /(aurora_tonight|polarlicht_heute_nacht)/i },
    emergency_number: { domain: "sensor", re: /(emergency_number|notrufnummer)/i },
    calling_code: { domain: "sensor", re: /(calling_code|vorwahl)/i },
    capital: { domain: "sensor", re: /(?:_|^)(capital|hauptstadt)$/i },
    languages: { domain: "sensor", re: /(?:_|^)(languages|sprachen)$/i },
    plug_type: { domain: "sensor", re: /(plug_type|steckertyp)/i },
    tap_water: { domain: "binary_sensor", re: /(tap_water|leitungswasser)/i },
  };

  /* ------------------------------------------------------------------ *
   *  Helpers                                                           *
   * ------------------------------------------------------------------ */

  function getLang(hass, config) {
    if (config?.language === "de" || config?.language === "en") return config.language;
    const raw = (hass?.locale?.language || hass?.language || "en").toLowerCase();
    return raw.startsWith("de") ? "de" : "en";
  }

  function t(lang) {
    return I18N[lang] || I18N.en;
  }

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function countryCodeToFlag(code) {
    if (!code || typeof code !== "string" || code.length !== 2) return "";
    const upper = code.toUpperCase();
    const base = 0x1f1e6;
    const a = upper.charCodeAt(0) - 65;
    const b = upper.charCodeAt(1) - 65;
    if (a < 0 || a > 25 || b < 0 || b > 25) return "";
    return String.fromCodePoint(base + a, base + b);
  }

  function isAvailable(stateObj) {
    return Boolean(stateObj && stateObj.state !== "unavailable" && stateObj.state !== "unknown" && stateObj.state !== "");
  }

  function numVal(stateObj) {
    if (!isAvailable(stateObj)) return null;
    const n = Number(stateObj.state);
    return Number.isFinite(n) ? n : null;
  }

  function formatNumber(val, lang, digits = 1) {
    if (val === null || val === undefined || !Number.isFinite(Number(val))) return "—";
    try {
      return new Intl.NumberFormat(lang === "de" ? "de-DE" : "en-US", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      }).format(Number(val));
    } catch {
      return Number(val).toFixed(digits);
    }
  }

  function formatTime(isoStr, lang) {
    if (!isoStr) return "—";
    const d = new Date(isoStr);
    if (Number.isNaN(d.getTime())) return String(isoStr);
    try {
      return new Intl.DateTimeFormat(lang === "de" ? "de-DE" : "en-GB", {
        hour: "2-digit",
        minute: "2-digit",
      }).format(d);
    } catch {
      return d.toTimeString().slice(0, 5);
    }
  }

  /* Wall clock of the destination: the integration sends its UTC offset along */
  function formatDestinationTime(isoStr) {
    const match = /T(\d{2}:\d{2})/.exec(String(isoStr ?? ""));
    return match ? match[1] : "—";
  }

  function formatDate(isoStr, lang) {
    if (!isoStr) return "—";
    const d = new Date(isoStr);
    if (Number.isNaN(d.getTime())) return String(isoStr);
    try {
      return new Intl.DateTimeFormat(lang === "de" ? "de-DE" : "en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
      }).format(d);
    } catch {
      return String(isoStr);
    }
  }

  function formatStateWithUnit(stateObj, lang, fallbackDigits = null) {
    if (!isAvailable(stateObj)) return "—";
    const raw = stateObj.state;
    const unit = stateObj.attributes?.unit_of_measurement || "";
    const n = Number(raw);
    if (Number.isFinite(n) && fallbackDigits !== null) {
      return `${formatNumber(n, lang, fallbackDigits)}${unit ? " " + unit : ""}`;
    }
    if (Number.isFinite(n) && unit) {
      const decimals = raw.includes(".") ? Math.min(2, raw.split(".")[1].length) : 0;
      return `${formatNumber(n, lang, decimals)} ${unit}`;
    }
    return `${raw}${unit ? " " + unit : ""}`;
  }

  function weatherIcon(condition) {
    const map = {
      "clear-night": "mdi:weather-night",
      cloudy: "mdi:weather-cloudy",
      exceptional: "mdi:alert-circle-outline",
      fog: "mdi:weather-fog",
      hail: "mdi:weather-hail",
      lightning: "mdi:weather-lightning",
      "lightning-rainy": "mdi:weather-lightning-rainy",
      partlycloudy: "mdi:weather-partly-cloudy",
      pouring: "mdi:weather-pouring",
      rainy: "mdi:weather-rainy",
      snowy: "mdi:weather-snowy",
      "snowy-rainy": "mdi:weather-snowy-rainy",
      sunny: "mdi:weather-sunny",
      windy: "mdi:weather-windy",
      "windy-variant": "mdi:weather-windy-variant",
    };
    return map[condition] || "mdi:weather-partly-cloudy";
  }

  function aqiMeta(aqi, strings) {
    if (aqi === null) return { color: "#90a4ae", label: "—" };
    if (aqi <= 20) return { color: "#2e9e5b", label: strings.aqi_levels.good };
    if (aqi <= 40) return { color: "#68b648", label: strings.aqi_levels.fair };
    if (aqi <= 60) return { color: "#e69500", label: strings.aqi_levels.moderate };
    if (aqi <= 80) return { color: "#e06030", label: strings.aqi_levels.poor };
    return { color: "#dc4a3d", label: strings.aqi_levels.very_poor };
  }

  function uvMeta(uv, strings) {
    if (uv === null) return { color: "#90a4ae", label: "—" };
    if (uv < 3) return { color: "#2e9e5b", label: strings.uv_levels.low };
    if (uv < 6) return { color: "#e69500", label: strings.uv_levels.moderate };
    if (uv < 8) return { color: "#e06030", label: strings.uv_levels.high };
    if (uv < 11) return { color: "#dc4a3d", label: strings.uv_levels.very_high };
    return { color: "#8e44ad", label: strings.uv_levels.extreme };
  }

  function advisoryMeta(level, strings) {
    const map = {
      none: { color: "#2e9e5b", icon: "mdi:shield-check", label: strings.advisory_levels.none, severity: 0 },
      situation_notice: { color: "#e69500", icon: "mdi:shield-alert-outline", label: strings.advisory_levels.situation_notice, severity: 1 },
      partial_travel_warning: { color: "#e06030", icon: "mdi:alert-outline", label: strings.advisory_levels.partial_travel_warning, severity: 2 },
      travel_warning: { color: "#dc4a3d", icon: "mdi:shield-off", label: strings.advisory_levels.travel_warning, severity: 3 },
    };
    return map[level] || map.none;
  }

  function auroraMeta(chance, kp, strings) {
    const c = chance || (kp >= 6 ? "high" : kp >= 4 ? "moderate" : kp >= 2 ? "low" : "none");
    const map = {
      none: { color: "#90a4ae", label: strings.aurora_levels.none },
      low: { color: "#5c9ce6", label: strings.aurora_levels.low },
      moderate: { color: "#6c5ce7", label: strings.aurora_levels.moderate },
      high: { color: "#2e9e5b", label: strings.aurora_levels.high },
    };
    return map[c] || map.none;
  }

  /* ------------------------------------------------------------------ *
   *  Device & Entity Auto-Discovery                                    *
   * ------------------------------------------------------------------ */

  function discoverDevices(hass) {
    if (!hass) return [];
    const results = new Map();

    // 1. Primary: Home Assistant device & entity registry (100% language-agnostic)
    if (hass.devices && hass.entities) {
      for (const [id, dev] of Object.entries(hass.devices)) {
        const isVm =
          dev?.manufacturer === MANUFACTURER ||
          (Array.isArray(dev?.identifiers) &&
            dev.identifiers.some((pair) => Array.isArray(pair) && pair[0] === PLATFORM_DOMAIN));
        if (!isVm) continue;
        results.set(id, {
          id,
          name: dev.name_by_user || dev.name || "Vacation Mode",
          method: "device_id",
        });
      }
      for (const entry of Object.values(hass.entities)) {
        if (entry?.platform === PLATFORM_DOMAIN && entry.device_id && !results.has(entry.device_id)) {
          const dev = hass.devices[entry.device_id];
          results.set(entry.device_id, {
            id: entry.device_id,
            name: dev?.name_by_user || dev?.name || entry.entity_id,
            method: "device_id",
          });
        }
      }
    }

    // 2. Fallback: Prefix matching from sensor.*_(country|land) when registry isn't loaded
    if (results.size === 0 && hass.states) {
      for (const entityId of Object.keys(hass.states)) {
        if (!entityId.startsWith("sensor.")) continue;
        const m = entityId.match(/^sensor\.(.+)_(country|land)$/);
        if (m && hass.states[entityId]?.attributes?.country_code !== undefined) {
          const prefix = m[1];
          if (!results.has(`prefix:${prefix}`)) {
            const label = prefix
              .replace(/^vacation_mode_?/, "")
              .replace(/_/g, " ")
              .replace(/\b\w/g, (ch) => ch.toUpperCase())
              .trim();
            results.set(`prefix:${prefix}`, {
              id: `prefix:${prefix}`,
              name: label ? `Vacation Mode (${label})` : "Vacation Mode",
              method: "prefix",
              prefix,
            });
          }
        }
      }
    }

    return Array.from(results.values());
  }

  function resolveEntities(hass, config) {
    const map = {};
    if (!hass?.states) return map;

    const devices = discoverDevices(hass);
    let selectedDeviceId = config?.device_id || "";
    if (!selectedDeviceId && devices.length > 0) {
      selectedDeviceId = devices[0].id;
    }

    // A) Match via HA entity registry (by device_id + translation_key)
    if (selectedDeviceId && !selectedDeviceId.startsWith("prefix:") && hass.entities) {
      const deviceEntries = Object.values(hass.entities).filter(
        (e) => e?.device_id === selectedDeviceId
      );
      for (const entry of deviceEntries) {
        if (entry.translation_key && ENTITY_KEYS.includes(entry.translation_key)) {
          map[entry.translation_key] = entry.entity_id;
          continue;
        }
        const [domain, obj] = entry.entity_id.split(".");
        for (const [key, matcher] of Object.entries(ENTITY_MATCHERS)) {
          if (map[key]) continue;
          if (matcher.domain === domain && matcher.re.test(obj)) {
            map[key] = entry.entity_id;
            break;
          }
        }
      }
    }

    // B) Fallback: Match via entity_id prefix
    let prefix = "";
    if (selectedDeviceId.startsWith("prefix:")) {
      prefix = selectedDeviceId.slice(7);
    } else if (!Object.keys(map).length && devices.length > 0 && devices[0].prefix) {
      prefix = devices[0].prefix;
    }

    if (prefix) {
      for (const entityId of Object.keys(hass.states)) {
        const [domain, obj] = entityId.split(".");
        if (!obj.startsWith(prefix)) continue;
        for (const [key, matcher] of Object.entries(ENTITY_MATCHERS)) {
          if (map[key]) continue;
          if (matcher.domain === domain && matcher.re.test(obj)) {
            map[key] = entityId;
            break;
          }
        }
      }
    }

    // C) Apply explicit user overrides from config.entities
    if (config?.entities && typeof config.entities === "object") {
      for (const [key, entityId] of Object.entries(config.entities)) {
        if (typeof entityId === "string" && entityId.trim()) {
          map[key] = entityId.trim();
        }
      }
    }

    // D) Back-compat: if user only configured top-level `entity` (e.g. country sensor)
    if (config?.entity && !map.country) {
      map.country = config.entity;
    }

    return map;
  }

  function findPersonEntity(hass, config) {
    if (config?.person_entity && hass?.states?.[config.person_entity]) {
      return hass.states[config.person_entity];
    }
    if (!hass?.states) return null;
    // Best-effort match from device name to a person.* entity
    const devices = discoverDevices(hass);
    const dev = devices.find((d) => d.id === config?.device_id) || devices[0];
    if (!dev) return null;
    const rawName = dev.name.toLowerCase();
    for (const [entityId, state] of Object.entries(hass.states)) {
      if (!entityId.startsWith("person.")) continue;
      const friendly = (state.attributes?.friendly_name || "").toLowerCase();
      const obj = entityId.split(".")[1].toLowerCase();
      if (friendly && rawName.includes(friendly)) return state;
      if (obj && rawName.includes(obj)) return state;
    }
    return null;
  }

  function dispatchMoreInfo(host, entityId) {
    if (!entityId) return;
    host.dispatchEvent(
      new CustomEvent("hass-more-info", {
        bubbles: true,
        composed: true,
        detail: { entityId },
      })
    );
  }

  function bindClickable(root, host) {
    root.querySelectorAll("[data-entity-id]").forEach((el) => {
      const entityId = el.getAttribute("data-entity-id");
      if (!entityId) return;
      el.addEventListener("click", (ev) => {
        if (ev.target.closest("[data-external-link]")) return;
        ev.stopPropagation();
        dispatchMoreInfo(host, entityId);
      });
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          ev.stopPropagation();
          dispatchMoreInfo(host, entityId);
        }
      });
    });
    root.querySelectorAll("[data-external-link]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
      });
    });
  }

  /* ------------------------------------------------------------------ *
   *  Shared CSS (Plant-Card Aesthetic + HA Theme Support)              *
   * ------------------------------------------------------------------ */

  const SHARED_STYLES = `
    :host {
      display: block;
      --vm-accent: var(--primary-color, #1e88e5);
      --vm-good: #2e9e5b;
      --vm-warn: #e69500;
      --vm-bad: #dc4a3d;
      --vm-marine: #0089a7;
      --vm-aurora: #6c5ce7;
      --vm-surface: var(--ha-card-background, var(--card-background-color, #ffffff));
      --vm-text: var(--primary-text-color, #1c1c1e);
      --vm-muted: var(--secondary-text-color, #6b7280);
      --vm-divider: var(--divider-color, rgba(127, 127, 127, 0.18));
      --vm-track: rgba(127, 127, 127, 0.14);
      --vm-hover: rgba(127, 127, 127, 0.08);
      --vm-radius: var(--ha-card-border-radius, 18px);
      font-family: var(--paper-font-body1_-_font-family, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
      color: var(--vm-text);
    }

    ha-card {
      position: relative;
      background: var(--vm-surface);
      border-radius: var(--vm-radius);
      border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--vm-divider));
      box-shadow: var(--ha-card-box-shadow, 0 2px 10px rgba(0, 0, 0, 0.04));
      overflow: visible;
      transition: box-shadow 0.2s ease;
    }

    .vm-card-wrap {
      padding-top: 16px;
    }

    .vm-card-wrap.no-avatar {
      padding-top: 0;
    }

    .vm-hero {
      position: relative;
      display: flex;
      align-items: center;
      gap: 16px;
      padding: 16px 20px 14px;
      min-height: 76px;
    }

    .vm-hero.with-avatar {
      padding-left: 112px;
      min-height: 82px;
    }

    .vm-avatar {
      position: absolute;
      top: -16px;
      left: 18px;
      width: 78px;
      height: 78px;
      border-radius: 50%;
      background: var(--vm-surface);
      border: 3px solid var(--vm-surface);
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.12), 0 0 0 1px var(--vm-divider);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      flex-shrink: 0;
      transition: transform 0.2s ease;
    }

    .vm-avatar[data-entity-id] {
      cursor: pointer;
    }
    .vm-avatar[data-entity-id]:hover {
      transform: scale(1.04);
    }

    .vm-avatar img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .vm-avatar .vm-flag {
      font-size: 44px;
      line-height: 1;
      transform: translateY(1px);
    }

    .vm-avatar .vm-icon-badge {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      background: color-mix(in srgb, var(--vm-accent) 12%, var(--vm-surface));
      color: var(--vm-accent);
      --mdc-icon-size: 36px;
    }

    .vm-title-block {
      flex: 1;
      min-width: 0;
    }

    .vm-title {
      font-size: 1.25rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.2;
      color: var(--vm-text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .vm-subtitle {
      margin-top: 3px;
      font-size: 0.875rem;
      color: var(--vm-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .vm-hero-aside {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 5px;
      flex-shrink: 0;
    }

    .vm-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      background: color-mix(in srgb, var(--pill-color, var(--vm-accent)) 13%, transparent);
      color: var(--pill-color, var(--vm-accent));
      white-space: nowrap;
      --mdc-icon-size: 14px;
    }

    .vm-temp-hero {
      font-size: 1.55rem;
      font-weight: 700;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
      line-height: 1;
    }

    /* Interactive clickable styling */
    .vm-clickable {
      cursor: pointer;
      transition: background-color 0.16s ease, transform 0.12s ease;
      -webkit-tap-highlight-color: transparent;
    }
    .vm-clickable:hover {
      background-color: var(--vm-hover);
    }
    .vm-clickable:active {
      transform: scale(0.99);
    }
    .vm-clickable:focus-visible {
      outline: 2px solid var(--vm-accent);
      outline-offset: -2px;
      border-radius: 8px;
    }

    /* Plant-card segmented range bar section */
    .vm-bars {
      border-top: 1px solid var(--vm-divider);
      padding: 10px 14px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .vm-bars-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 6px 18px;
    }

    .vm-bar-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 7px 8px;
      border-radius: 10px;
      min-width: 0;
    }

    .vm-bar-item > ha-icon {
      color: var(--bar-color, var(--vm-text));
      --mdc-icon-size: 20px;
      flex-shrink: 0;
    }

    .vm-bar-main {
      flex: 1;
      min-width: 0;
    }

    .vm-bar-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 5px;
      font-size: 0.72rem;
      color: var(--vm-muted);
    }

    .vm-bar-label {
      font-weight: 600;
      letter-spacing: 0.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .vm-bar-track {
      position: relative;
      height: 7px;
      border-radius: 999px;
      background: var(--vm-track);
      overflow: hidden;
    }

    .vm-bar-fill {
      position: absolute;
      top: 0;
      bottom: 0;
      left: 0;
      border-radius: 999px;
      background: var(--bar-color, var(--vm-good));
      transition: width 0.4s cubic-bezier(0.22, 1, 0.36, 1);
    }

    .vm-bar-scale {
      display: flex;
      justify-content: space-between;
      margin-top: 3px;
      font-size: 0.68rem;
      color: var(--vm-muted);
      font-variant-numeric: tabular-nums;
      opacity: 0.85;
    }

    .vm-bar-value {
      font-size: 0.92rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      color: var(--vm-text);
      min-width: 58px;
      text-align: right;
    }

    /* Quick chips strip */
    .vm-chips {
      border-top: 1px solid var(--vm-divider);
      padding: 10px 14px 12px;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .vm-chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 11px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 500;
      background: color-mix(in srgb, var(--chip-color, var(--vm-text)) 9%, transparent);
      color: var(--vm-text);
      border: 1px solid color-mix(in srgb, var(--chip-color, var(--vm-divider)) 22%, transparent);
      --mdc-icon-size: 15px;
      max-width: 100%;
    }
    .vm-chip ha-icon {
      color: var(--chip-color, var(--vm-accent));
      flex-shrink: 0;
    }
    .vm-chip strong {
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .vm-chip span {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    /* Monstera-style 2-column hairline grid */
    .vm-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      border-top: 1px solid var(--vm-divider);
    }

    .vm-grid-item {
      display: flex;
      gap: 11px;
      padding: 15px 18px;
      min-width: 0;
      border-bottom: 1px solid var(--vm-divider);
      position: relative;
    }

    .vm-grid-item:nth-child(odd) {
      border-right: 1px solid var(--vm-divider);
    }

    /* Remove bottom border from last row */
    .vm-grid-item:last-child,
    .vm-grid-item:nth-last-child(2):nth-child(odd) {
      border-bottom: none;
    }

    .vm-grid-icon {
      color: var(--item-color, var(--vm-muted));
      --mdc-icon-size: 22px;
      flex-shrink: 0;
      margin-top: 1px;
    }

    .vm-grid-body {
      flex: 1;
      min-width: 0;
    }

    .vm-grid-label {
      font-size: 0.85rem;
      font-weight: 700;
      color: var(--vm-text);
      line-height: 1.25;
    }

    .vm-grid-value {
      margin-top: 4px;
      font-size: 0.92rem;
      font-weight: 600;
      color: var(--value-color, var(--vm-text));
      font-variant-numeric: tabular-nums;
      word-break: break-word;
    }

    .vm-grid-desc {
      margin-top: 3px;
      font-size: 0.78rem;
      line-height: 1.38;
      color: var(--vm-muted);
      word-break: break-word;
    }

    .vm-rows {
      border-top: 1px solid var(--vm-divider);
      display: flex;
      flex-direction: column;
    }

    .vm-row {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 13px 20px;
      border-bottom: 1px solid var(--vm-divider);
    }
    .vm-row:last-child {
      border-bottom: none;
    }

    .vm-row-icon {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      background: color-mix(in srgb, var(--row-color, var(--vm-muted)) 12%, transparent);
      color: var(--row-color, var(--vm-muted));
      --mdc-icon-size: 19px;
      margin-top: 1px;
    }

    .vm-row-body {
      flex: 1;
      min-width: 0;
    }

    .vm-row-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .vm-row-title {
      font-size: 0.88rem;
      font-weight: 700;
      color: var(--vm-text);
    }

    .vm-row-val {
      font-size: 0.84rem;
      font-weight: 600;
      color: var(--row-color, var(--vm-text));
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }

    .vm-row-sub {
      margin-top: 3px;
      font-size: 0.78rem;
      color: var(--vm-muted);
      line-height: 1.38;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .vm-ext-link {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      margin-top: 5px;
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--vm-accent);
      text-decoration: none;
      --mdc-icon-size: 13px;
    }
    .vm-ext-link:hover {
      text-decoration: underline;
    }

    .vm-empty {
      padding: 26px 20px;
      text-align: center;
      color: var(--vm-muted);
    }
    .vm-empty ha-icon {
      --mdc-icon-size: 36px;
      color: var(--vm-accent);
      opacity: 0.75;
      margin-bottom: 8px;
    }
    .vm-empty-title {
      font-weight: 700;
      color: var(--vm-text);
      margin-bottom: 4px;
    }
    .vm-empty-sub {
      font-size: 0.84rem;
      line-height: 1.4;
    }

    @media (max-width: 420px) {
      .vm-grid {
        grid-template-columns: 1fr;
      }
      .vm-grid-item:nth-child(odd) {
        border-right: none;
      }
      .vm-grid-item:nth-last-child(2):nth-child(odd) {
        border-bottom: 1px solid var(--vm-divider);
      }
      .vm-hero.with-avatar {
        padding-left: 102px;
      }
      .vm-avatar {
        width: 68px;
        height: 68px;
        left: 14px;
      }
    }
  `;

  /* ------------------------------------------------------------------ *
   *  Shared Render Snippets                                            *
   * ------------------------------------------------------------------ */

  function renderEmptyState(strings) {
    return `
      <ha-card>
        <div class="vm-empty">
          <ha-icon icon="mdi:map-marker-radius-outline"></ha-icon>
          <div class="vm-empty-title">${esc(strings.no_device)}</div>
          <div class="vm-empty-sub">${esc(strings.no_device_hint)}</div>
        </div>
      </ha-card>
    `;
  }

  function renderRangeBar({ entityId, icon, label, valueText, percent, minLabel, maxLabel, color }) {
    const pct = Math.max(0, Math.min(100, Number.isFinite(percent) ? percent : 0));
    const attrs = entityId
      ? `class="vm-bar-item vm-clickable" role="button" tabindex="0" data-entity-id="${esc(entityId)}"`
      : `class="vm-bar-item"`;
    return `
      <div ${attrs} style="--bar-color:${esc(color)};">
        <ha-icon icon="${esc(icon)}"></ha-icon>
        <div class="vm-bar-main">
          <div class="vm-bar-top">
            <span class="vm-bar-label">${esc(label)}</span>
          </div>
          <div class="vm-bar-track">
            <div class="vm-bar-fill" style="width:${pct.toFixed(1)}%;"></div>
          </div>
          <div class="vm-bar-scale">
            <span>${esc(minLabel)}</span>
            <span>${esc(maxLabel)}</span>
          </div>
        </div>
        <div class="vm-bar-value">${esc(valueText)}</div>
      </div>
    `;
  }

  function renderGridItem({ entityId, icon, label, value, desc, iconColor, valueColor }) {
    const attrs = entityId
      ? `class="vm-grid-item vm-clickable" role="button" tabindex="0" data-entity-id="${esc(entityId)}"`
      : `class="vm-grid-item"`;
    const style = [
      iconColor ? `--item-color:${iconColor};` : "",
      valueColor ? `--value-color:${valueColor};` : "",
    ].join("");
    return `
      <div ${attrs} style="${esc(style)}">
        <ha-icon class="vm-grid-icon" icon="${esc(icon)}"></ha-icon>
        <div class="vm-grid-body">
          <div class="vm-grid-label">${esc(label)}</div>
          <div class="vm-grid-value">${esc(value)}</div>
          ${desc ? `<div class="vm-grid-desc">${esc(desc)}</div>` : ""}
        </div>
      </div>
    `;
  }

  function renderChip({ entityId, icon, text, strong, color }) {
    const attrs = entityId
      ? `class="vm-chip vm-clickable" role="button" tabindex="0" data-entity-id="${esc(entityId)}"`
      : `class="vm-chip"`;
    return `
      <div ${attrs} style="--chip-color:${esc(color || "var(--vm-accent)")};">
        <ha-icon icon="${esc(icon)}"></ha-icon>
        <span>${strong ? `<strong>${esc(strong)}</strong> ` : ""}${esc(text)}</span>
      </div>
    `;
  }

  function getPlaceInfo(hass, entities, config, strings) {
    const countryObj = entities.country ? hass.states[entities.country] : null;
    const countryName = isAvailable(countryObj) ? countryObj.state : "";
    const countryCode = countryObj?.attributes?.country_code || "";
    const city = countryObj?.attributes?.city || "";
    const region = countryObj?.attributes?.region || "";
    const flag = countryCodeToFlag(countryCode);
    const localTimeObj = entities.local_time ? hass.states[entities.local_time] : null;
    const localTime = isAvailable(localTimeObj) ? localTimeObj.state : "";

    const defaultTitle = city || countryName || "Vacation Mode";
    const subParts = [];
    if (city && countryName) subParts.push(countryName);
    else if (region && region !== city) subParts.push(region);
    if (localTime) subParts.push(localTime);

    return {
      countryObj,
      countryName,
      countryCode,
      city,
      region,
      flag,
      localTime,
      title: config?.title || defaultTitle,
      subtitle: config?.subtitle || subParts.join(" · ") || strings.overview,
    };
  }

  /* ------------------------------------------------------------------ *
   *  Base Card Class                                                   *
   * ------------------------------------------------------------------ */

  class VacationModeBaseCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._config = {};
      this._hass = null;
    }

    setConfig(config) {
      this._config = { ...(config || {}) };
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    get hass() {
      return this._hass;
    }

    getCardSize() {
      return 3;
    }

    static getConfigElement() {
      return document.createElement("vacation-mode-card-editor");
    }

    _accentStyle() {
      return this._config?.accent_color
        ? `--vm-accent:${this._config.accent_color};`
        : "";
    }

    _render() {
      if (!this.shadowRoot || !this._hass) return;
      const lang = getLang(this._hass, this._config);
      const strings = t(lang);
      const entities = resolveEntities(this._hass, this._config);

      if (!Object.keys(entities).length) {
        this.shadowRoot.innerHTML = `<style>${SHARED_STYLES}</style>${renderEmptyState(strings)}`;
        return;
      }

      const content = this._renderContent(this._hass, entities, lang, strings);
      this.shadowRoot.innerHTML = `
        <style>${SHARED_STYLES}</style>
        <div style="${esc(this._accentStyle())}">${content}</div>
      `;
      bindClickable(this.shadowRoot, this);
    }

    _renderContent() {
      return "";
    }
  }

  /* ------------------------------------------------------------------ *
   *  Modular Unified Card (presets set defaults; every slot editable)  *
   * ------------------------------------------------------------------ */

  const DEFAULT_PRESET = "overview";
  const VALID_PRESETS = ["overview", "weather", "details", "alerts", "empty"];
  const VALID_AVATAR_TYPES = ["flag", "icon", "entity", "none"];
  const DEFAULT_HEADER_VALUE = "temperature";
  const DEFAULT_HEADER_CHIP = "trip_duration";

  function getEffectiveHeaderValue(cfg) {
    if (typeof cfg?.header_right_value === "string" && cfg.header_right_value) {
      return cfg.header_right_value;
    }
    if (Array.isArray(cfg?.header_aside)) {
      return cfg.header_aside[0] || "none";
    }
    return DEFAULT_HEADER_VALUE;
  }

  function getEffectiveHeaderChip(cfg) {
    if (typeof cfg?.header_right_chip === "string" && cfg.header_right_chip) {
      return cfg.header_right_chip;
    }
    if (Array.isArray(cfg?.header_aside)) {
      return cfg.header_aside[1] || "none";
    }
    return DEFAULT_HEADER_CHIP;
  }

  function getEffectiveAvatarType(cfg) {
    if (VALID_AVATAR_TYPES.includes(cfg?.avatar_type)) return cfg.avatar_type;
    if (cfg?.show_person_photo && cfg?.person_entity) return "entity";
    return "flag";
  }

  const PRESETS = {
    overview: {
      bars: ["temperature", "air_quality", "uv_index"],
      chips: ["exchange_rate", "next_holiday", "distance"],
      grid: [],
      rows: ["travel_advisory", "earthquake_count", "tap_water", "holiday_today", "aurora", "snow_depth"],
    },
    weather: {
      bars: ["temp_max", "humidity", "uv_index", "air_quality", "aurora"],
      chips: [],
      grid: ["sunrise", "sunset", "local_time", "precipitation", "pollen", "water_temperature", "wave_height", "tide", "snow_depth", "elevation"],
      rows: [],
    },
    details: {
      bars: [],
      chips: [],
      grid: ["emergency_number", "calling_code", "capital", "languages", "plug_type", "tap_water", "exchange_rate", "next_holiday", "local_time", "distance"],
      rows: ["travel_advisory", "earthquake_count", "holiday_today", "aurora", "snow_depth"],
    },
    alerts: {
      bars: [],
      chips: [],
      grid: [],
      rows: ["travel_advisory", "earthquake_count", "tap_water", "holiday_today", "aurora", "snow_depth"],
    },
    empty: {
      bars: [],
      chips: [],
      grid: [],
      rows: [],
    },
  };

  const BAR_ITEM_IDS = [
    "temperature",
    "temp_max",
    "humidity",
    "uv_index",
    "air_quality",
    "aurora",
    "precipitation",
    "pollen",
    "water_temperature",
    "wave_height",
    "snow_depth",
    "earthquake_count",
  ];

  const ALL_ITEM_IDS = [
    "temperature",
    "temp_max",
    "humidity",
    "uv_index",
    "air_quality",
    "aurora",
    "aurora_tonight",
    "precipitation",
    "pollen",
    "water_temperature",
    "wave_height",
    "tide",
    "snow_depth",
    "elevation",
    "sunrise",
    "sunset",
    "local_time",
    "distance",
    "trip_duration",
    "emergency_number",
    "calling_code",
    "capital",
    "languages",
    "plug_type",
    "tap_water",
    "exchange_rate",
    "next_holiday",
    "holiday_today",
    "travel_advisory",
    "earthquake_count",
  ];

  function normalizePreset(raw) {
    if (VALID_PRESETS.includes(raw)) return raw;
    if (raw === "status") return "alerts";
    if (raw === "facts") return "details";
    if (raw === "nature") return "weather";
    return DEFAULT_PRESET;
  }

  function isChipsOnlyRelevant(cfg) {
    if (cfg?.chips_only_relevant !== undefined) return Boolean(cfg.chips_only_relevant);
    return cfg?.only_relevant !== false;
  }

  function getEffectivePreset(cfg, fallbackPreset = DEFAULT_PRESET) {
    return normalizePreset(cfg?.preset || cfg?.view || fallbackPreset);
  }

  function getEffectiveSection(cfg, section, fallbackPreset = DEFAULT_PRESET) {
    if (Array.isArray(cfg?.[section])) return cfg[section];
    const preset = getEffectivePreset(cfg, fallbackPreset);
    return [...(PRESETS[preset]?.[section] || [])];
  }

  function getItemLabel(id, strings) {
    const map = {
      temperature: strings.temperature,
      temp_max: strings.temp_max,
      humidity: strings.humidity,
      uv_index: strings.uv_index,
      air_quality: strings.air_quality,
      aurora: strings.aurora_chance,
      aurora_tonight: strings.aurora_tonight,
      precipitation: strings.precipitation,
      pollen: strings.pollen,
      water_temperature: strings.water_temp,
      wave_height: strings.wave_height,
      tide: strings.tide,
      snow_depth: strings.snow_depth,
      elevation: strings.elevation,
      sunrise: strings.sunrise,
      sunset: strings.sunset,
      local_time: strings.local_time,
      distance: strings.distance,
      trip_duration: strings.trip_duration,
      emergency_number: strings.emergency,
      calling_code: strings.calling_code,
      capital: strings.capital,
      languages: strings.languages,
      plug_type: strings.plug_type,
      tap_water: strings.tap_water,
      exchange_rate: strings.exchange_rate,
      next_holiday: strings.next_holiday,
      holiday_today: strings.holiday_today,
      travel_advisory: strings.travel_advisory,
      earthquake_count: strings.earthquakes,
    };
    return map[id] || id;
  }

  function resolveItemData(id, hass, entities, lang, strings, cfg) {
    const wObj = entities.weather ? hass.states[entities.weather] : null;
    const tempUnit = wObj?.attributes?.temperature_unit || "°C";

    switch (id) {
      case "temperature": {
        const curTemp = wObj?.attributes?.temperature;
        const maxObj = entities.temperature_max ? hass.states[entities.temperature_max] : null;
        const tVal = curTemp !== undefined && curTemp !== null ? Number(curTemp) : numVal(maxObj);
        if (tVal === null || !Number.isFinite(tVal)) return null;
        const cond = wObj?.state;
        const condLabel = cond && strings.conditions[cond] ? strings.conditions[cond] : "";
        const color = tVal < 5 ? "#3b82f6" : tVal < 15 ? "#0089a7" : tVal <= 28 ? "#2e9e5b" : tVal <= 34 ? "#e69500" : "#dc4a3d";
        const unit = wObj?.attributes?.temperature_unit || maxObj?.attributes?.unit_of_measurement || tempUnit;
        const entityId = wObj ? entities.weather : entities.temperature_max;
        const valueText = `${formatNumber(tVal, lang, 1)} ${unit}`;
        return {
          id, entityId, icon: "mdi:thermometer", color,
          label: strings.temperature,
          value: valueText,
          desc: condLabel,
          relevant: true, severity: 0,
          bar: {
            label: condLabel ? `${strings.temperature} · ${condLabel}` : strings.temperature,
            valueText,
            percent: ((tVal + 10) / 55) * 100,
            minLabel: "-10°",
            maxLabel: "45°",
          },
        };
      }
      case "temp_max": {
        const maxObj = entities.temperature_max ? hass.states[entities.temperature_max] : null;
        const v = numVal(maxObj);
        if (v === null) return null;
        const unit = maxObj.attributes?.unit_of_measurement || tempUnit;
        const color = v < 5 ? "#3b82f6" : v < 15 ? "#0089a7" : v <= 28 ? "#2e9e5b" : v <= 34 ? "#e69500" : "#dc4a3d";
        const valueText = `${formatNumber(v, lang, 1)} ${unit}`;
        return {
          id, entityId: entities.temperature_max, icon: "mdi:thermometer-high", color,
          label: strings.temp_max, value: valueText, desc: "",
          relevant: true, severity: 0,
          bar: { valueText, percent: ((v + 10) / 55) * 100, minLabel: "-10°", maxLabel: "45°" },
        };
      }
      case "humidity": {
        const humidity = wObj?.attributes?.humidity;
        if (humidity === undefined || humidity === null || !Number.isFinite(Number(humidity))) return null;
        const h = Number(humidity);
        const valueText = `${formatNumber(h, lang, 0)} %`;
        return {
          id, entityId: entities.weather, icon: "mdi:water-percent", color: "#0089a7",
          label: strings.humidity, value: valueText, desc: "",
          relevant: true, severity: 0,
          bar: { valueText, percent: h, minLabel: "0%", maxLabel: "100%" },
        };
      }
      case "uv_index": {
        const uv = wObj?.attributes?.uv_index;
        if (uv === undefined || uv === null || !Number.isFinite(Number(uv))) return null;
        const v = Number(uv);
        const meta = uvMeta(v, strings);
        const valueText = `${formatNumber(v, lang, 1)}`;
        return {
          id, entityId: entities.weather, icon: "mdi:white-balance-sunny", color: meta.color,
          label: strings.uv_index, value: valueText, desc: meta.label,
          relevant: v >= 3, severity: 0,
          bar: { label: `${strings.uv_index} · ${meta.label}`, valueText, percent: (v / 11) * 100, minLabel: "0", maxLabel: "11+" },
        };
      }
      case "air_quality": {
        const aqiObj = entities.air_quality_index ? hass.states[entities.air_quality_index] : null;
        const aqi = numVal(aqiObj);
        if (aqi === null) return null;
        const meta = aqiMeta(aqi, strings);
        const valueText = `${Math.round(aqi)} AQI`;
        return {
          id, entityId: entities.air_quality_index, icon: "mdi:air-filter", color: meta.color,
          label: strings.air_quality, value: valueText, desc: meta.label,
          relevant: aqi > 40, severity: 0,
          bar: { label: `${strings.air_quality} · ${meta.label}`, valueText, percent: (aqi / 100) * 100, minLabel: "0", maxLabel: "100" },
        };
      }
      case "aurora": {
        const kpObj = entities.aurora_kp ? hass.states[entities.aurora_kp] : null;
        const chanceObj = entities.aurora_chance ? hass.states[entities.aurora_chance] : null;
        if (!isAvailable(chanceObj) && !isAvailable(kpObj)) return null;
        const kp = numVal(kpObj) ?? chanceObj?.attributes?.kp_index ?? null;
        const chance = chanceObj?.state || kpObj?.attributes?.chance || "none";
        // The integration knows darkness, clouds and latitude; Kp alone does not.
        const active = isAvailable(chanceObj) ? chance !== "none" : kp !== null && kp >= 4;
        const meta = auroraMeta(chance, kp, strings);
        const a = chanceObj?.attributes || kpObj?.attributes || {};
        const extra = [];
        if (a.limited_by && strings.aurora_limits[a.limited_by]) extra.push(strings.aurora_limits[a.limited_by]);
        if (a.min_latitude !== undefined && a.min_latitude !== null) extra.push(`${strings.min_lat}: ${formatNumber(a.min_latitude, lang, 0)}°`);
        if (a.cloud_cover !== undefined && a.cloud_cover !== null) extra.push(`${strings.clouds}: ${formatNumber(a.cloud_cover, lang, 0)}%`);
        const valueText = kp !== null ? `${meta.label} · Kp ${formatNumber(kp, lang, 1)}` : meta.label;
        return {
          id, entityId: entities.aurora_chance || entities.aurora_kp, icon: "mdi:aurora", color: meta.color,
          label: strings.aurora_chance, value: valueText, desc: extra.join(" · "),
          relevant: active, severity: active ? 1 : 0,
          bar: kp !== null ? {
            label: `${strings.aurora_kp} · ${meta.label}`,
            valueText: `Kp ${formatNumber(kp, lang, 2)}`,
            percent: (kp / 9) * 100,
            minLabel: "0",
            maxLabel: "9",
          } : null,
        };
      }
      case "aurora_tonight": {
        const obj = entities.aurora_tonight ? hass.states[entities.aurora_tonight] : null;
        if (!isAvailable(obj)) return null;
        const a = obj.attributes || {};
        const active = obj.state !== "none";
        const meta = auroraMeta(obj.state, null, strings);
        const extra = [];
        if (active && a.best_time) extra.push(strings.aurora_best_time(formatDestinationTime(a.best_time)));
        if (a.limited_by && strings.aurora_limits[a.limited_by]) extra.push(strings.aurora_limits[a.limited_by]);
        return {
          id, entityId: entities.aurora_tonight, icon: "mdi:weather-night", color: meta.color,
          label: strings.aurora_tonight, value: meta.label, desc: extra.join(" · "),
          relevant: active, severity: active ? 1 : 0,
        };
      }
      case "precipitation": {
        const obj = entities.precipitation ? hass.states[entities.precipitation] : null;
        const v = numVal(obj);
        if (!isAvailable(obj) || v === null) return null;
        const valueText = formatStateWithUnit(obj, lang, 1);
        return {
          id, entityId: entities.precipitation, icon: "mdi:weather-rainy", color: v > 0 ? "#1e88e5" : "#607d8b",
          label: strings.precipitation, value: valueText, desc: "",
          relevant: v > 0, severity: 0,
          bar: { valueText, percent: (v / 20) * 100, minLabel: "0", maxLabel: "20+" },
        };
      }
      case "pollen": {
        const obj = entities.pollen ? hass.states[entities.pollen] : null;
        const v = numVal(obj);
        if (!isAvailable(obj) || v === null) return null;
        const valueText = formatStateWithUnit(obj, lang, 1);
        return {
          id, entityId: entities.pollen, icon: "mdi:flower-pollen", color: v > 0 ? "#68b648" : "#607d8b",
          label: strings.pollen, value: valueText, desc: "",
          relevant: v > 0, severity: 0,
          bar: { valueText, percent: (v / 100) * 100, minLabel: "0", maxLabel: "100+" },
        };
      }
      case "water_temperature": {
        const obj = entities.water_temperature ? hass.states[entities.water_temperature] : null;
        const v = numVal(obj);
        if (!isAvailable(obj) || v === null) return null;
        const valueText = formatStateWithUnit(obj, lang, 1);
        return {
          id, entityId: entities.water_temperature, icon: "mdi:waves", color: "#0089a7",
          label: strings.water_temp, value: valueText, desc: "",
          relevant: true, severity: 0,
          bar: { valueText, percent: (v / 32) * 100, minLabel: "0°", maxLabel: "32°" },
        };
      }
      case "wave_height": {
        const obj = entities.wave_height ? hass.states[entities.wave_height] : null;
        const v = numVal(obj);
        if (!isAvailable(obj) || v === null) return null;
        const period = obj.attributes?.wave_period;
        const valueText = formatStateWithUnit(obj, lang, 1);
        return {
          id, entityId: entities.wave_height, icon: "mdi:wave", color: "#0089a7",
          label: strings.wave_height, value: valueText,
          desc: period !== undefined && period !== null ? `${formatNumber(period, lang, 1)} s` : "",
          relevant: true, severity: 0,
          bar: { valueText, percent: (v / 5) * 100, minLabel: "0 m", maxLabel: "5+ m" },
        };
      }
      case "tide": {
        const obj = entities.tide ? hass.states[entities.tide] : null;
        if (!isAvailable(obj)) return null;
        const next = obj.attributes?.upcoming?.[0];
        const direction = strings.tide_states[obj.state] || obj.state;
        return {
          id, entityId: entities.tide, icon: "mdi:waves", color: "#0089a7",
          label: strings.tide,
          value: next
            ? `${next.type === "high" ? strings.tide_high : strings.tide_low} ${formatDestinationTime(next.time)}`
            : direction,
          desc: next ? `${direction} · ${formatNumber(next.height, lang, 1)} m` : "",
          relevant: true, severity: 0,
        };
      }
      case "snow_depth": {
        const obj = entities.snow_depth ? hass.states[entities.snow_depth] : null;
        const v = numVal(obj);
        if (!isAvailable(obj) || v === null) return null;
        const sf = obj.attributes?.snowfall_sum_today;
        const valueText = formatStateWithUnit(obj, lang, 2);
        return {
          id, entityId: entities.snow_depth, icon: "mdi:snowflake", color: v > 0 ? "#5c9ce6" : "#607d8b",
          label: strings.snow_depth, value: valueText,
          desc: sf !== undefined && sf !== null && sf > 0 ? `${strings.snowfall_today}: ${formatNumber(sf, lang, 1)} cm` : "",
          relevant: v > 0, severity: v > 0 ? 1 : 0,
          bar: { valueText, percent: (v / 2) * 100, minLabel: "0", maxLabel: "2+ m" },
        };
      }
      case "elevation": {
        const obj = entities.elevation ? hass.states[entities.elevation] : null;
        const fromCountry = entities.country ? hass.states[entities.country]?.attributes?.elevation : null;
        const hasSensor = isAvailable(obj);
        if (!hasSensor && (fromCountry === null || fromCountry === undefined)) return null;
        return {
          id, entityId: hasSensor ? entities.elevation : entities.country, icon: "mdi:elevation-rise", color: "var(--vm-accent)",
          label: strings.elevation,
          value: hasSensor ? formatStateWithUnit(obj, lang, 0) : `${formatNumber(fromCountry, lang, 0)} m`,
          desc: "",
          relevant: true, severity: 0,
        };
      }
      case "sunrise": {
        const obj = entities.sunrise ? hass.states[entities.sunrise] : null;
        if (!isAvailable(obj)) return null;
        return {
          id, entityId: entities.sunrise, icon: "mdi:weather-sunset-up", color: "#e69500",
          label: strings.sunrise, value: formatTime(obj.state, lang), desc: "",
          relevant: true, severity: 0,
        };
      }
      case "sunset": {
        const obj = entities.sunset ? hass.states[entities.sunset] : null;
        if (!isAvailable(obj)) return null;
        return {
          id, entityId: entities.sunset, icon: "mdi:weather-sunset-down", color: "#e06030",
          label: strings.sunset, value: formatTime(obj.state, lang), desc: "",
          relevant: true, severity: 0,
        };
      }
      case "local_time": {
        const obj = entities.local_time ? hass.states[entities.local_time] : null;
        if (!isAvailable(obj)) return null;
        const diffObj = entities.time_difference ? hass.states[entities.time_difference] : null;
        const diff = numVal(diffObj);
        const diffText = diff !== null && diff !== 0
          ? `${diff >= 0 ? "+" : ""}${formatNumber(diff, lang, diff % 1 === 0 ? 0 : 1)} h`
          : "";
        const a = obj.attributes || {};
        return {
          id, entityId: entities.local_time, icon: "mdi:clock-outline", color: "var(--vm-accent)",
          label: strings.local_time, value: obj.state,
          desc: [a.timezone, a.utc_offset ? `UTC${a.utc_offset}` : "", diffText].filter(Boolean).join(" · "),
          relevant: true, severity: 0,
        };
      }
      case "distance": {
        const obj = entities.distance_home ? hass.states[entities.distance_home] : null;
        const v = numVal(obj);
        if (v === null) return null;
        const unit = obj.attributes?.unit_of_measurement || "km";
        return {
          id, entityId: entities.distance_home, icon: "mdi:home-export-outline", color: "#607d8b",
          label: strings.distance,
          value: `${formatNumber(v, lang, 0)} ${unit}`,
          chipStrong: `${formatNumber(v, lang, 0)} ${unit}`,
          chipText: strings.from_home,
          desc: "",
          relevant: v > 0, severity: 0,
        };
      }
      case "trip_duration": {
        const obj = entities.trip_duration ? hass.states[entities.trip_duration] : null;
        const v = numVal(obj);
        if (v === null) return null;
        return {
          id, entityId: entities.trip_duration, icon: "mdi:calendar-range", color: "var(--vm-accent)",
          label: strings.trip_duration,
          value: v > 0 ? strings.away_days(v) : strings.at_home,
          desc: "",
          relevant: v > 0, severity: 0,
        };
      }
      case "emergency_number": {
        const obj = entities.emergency_number ? hass.states[entities.emergency_number] : null;
        if (!isAvailable(obj)) return null;
        const a = obj.attributes || {};
        const breakdown = [];
        if (a.police) breakdown.push(`${strings.police}: ${a.police}`);
        if (a.ambulance) breakdown.push(`${strings.ambulance}: ${a.ambulance}`);
        if (a.fire) breakdown.push(`${strings.fire}: ${a.fire}`);
        return {
          id, entityId: entities.emergency_number, icon: "mdi:phone-alert", color: "#dc4a3d",
          label: strings.emergency, value: obj.state, desc: breakdown.join(" · "),
          relevant: true, severity: 0,
        };
      }
      case "calling_code":
      case "capital":
      case "languages": {
        const obj = entities[id] ? hass.states[entities[id]] : null;
        if (!isAvailable(obj)) return null;
        const icons = { calling_code: "mdi:phone", capital: "mdi:city", languages: "mdi:translate" };
        return {
          id, entityId: entities[id], icon: icons[id], color: "var(--vm-accent)",
          label: strings[id], value: obj.state, desc: "",
          relevant: true, severity: 0,
        };
      }
      case "plug_type": {
        const obj = entities.plug_type ? hass.states[entities.plug_type] : null;
        if (!isAvailable(obj)) return null;
        const a = obj.attributes || {};
        const elec = [a.voltage ? `${a.voltage} V` : "", a.frequency ? `${a.frequency} Hz` : ""].filter(Boolean).join(" · ");
        return {
          id, entityId: entities.plug_type, icon: "mdi:power-plug-outline", color: "var(--vm-accent)",
          label: strings.plug_type, value: obj.state, desc: elec,
          relevant: true, severity: 0,
        };
      }
      case "tap_water": {
        const obj = entities.tap_water ? hass.states[entities.tap_water] : null;
        if (!isAvailable(obj)) return null;
        const unsafe = obj.state === "on";
        const rating = obj.attributes?.rating || "";
        const color = !unsafe ? "#2e9e5b" : rating === "caution" ? "#e69500" : "#dc4a3d";
        const valueText = !unsafe
          ? strings.tap_water_safe
          : (rating === "caution" ? strings.tap_water_caution : strings.tap_water_unsafe);
        return {
          id, entityId: entities.tap_water,
          icon: unsafe ? "mdi:water-off-outline" : "mdi:water-check",
          color, valueColor: color,
          label: strings.tap_water, value: valueText, desc: "",
          relevant: unsafe, severity: !unsafe ? 0 : rating === "caution" ? 1 : 2,
        };
      }
      case "exchange_rate": {
        const obj = entities.exchange_rate ? hass.states[entities.exchange_rate] : null;
        const rate = numVal(obj);
        if (!isAvailable(obj) || rate === null) return null;
        const a = obj.attributes || {};
        const base = a.base_currency || "";
        const local = a.local_currency || "";
        const inv = a.inverse_rate ? `1 ${local} = ${formatNumber(a.inverse_rate, lang, 4)} ${base}` : "";
        return {
          id, entityId: entities.exchange_rate, icon: "mdi:currency-exchange", color: "var(--vm-accent)",
          label: strings.exchange_rate,
          value: `1 ${base} = ${formatNumber(rate, lang, rate >= 10 ? 2 : 3)} ${local}`,
          chipStrong: `1 ${base}`,
          chipText: `= ${formatNumber(rate, lang, rate >= 10 ? 2 : 3)} ${local}`,
          desc: inv,
          relevant: base !== local, severity: 0,
        };
      }
      case "next_holiday": {
        const obj = entities.next_holiday ? hass.states[entities.next_holiday] : null;
        if (!isAvailable(obj)) return null;
        const a = obj.attributes || {};
        const daysUntil = a.days_until;
        const hasDays = daysUntil !== undefined && daysUntil !== null;
        const dParts = [];
        if (a.date) dParts.push(formatDate(a.date, lang));
        if (hasDays) dParts.push(strings.in_days(Number(daysUntil)));
        return {
          id, entityId: entities.next_holiday, icon: "mdi:calendar-star", color: "#6c5ce7",
          label: strings.next_holiday, value: obj.state,
          chipText: hasDays ? `${obj.state} (${strings.in_days(Number(daysUntil))})` : obj.state,
          desc: dParts.join(" · "),
          relevant: hasDays && Number(daysUntil) <= 14, severity: 0,
        };
      }
      case "holiday_today": {
        const obj = entities.holiday_today ? hass.states[entities.holiday_today] : null;
        if (!isAvailable(obj)) return null;
        const isToday = obj.state === "on";
        const a = obj.attributes || {};
        return {
          id, entityId: entities.holiday_today,
          icon: isToday ? "mdi:party-popper" : "mdi:calendar-blank-outline",
          color: isToday ? "#6c5ce7" : "#607d8b",
          label: strings.holiday_today,
          value: isToday ? (a.name || strings.in_days(0)) : strings.no_holiday,
          desc: isToday ? (a.nationwide ? strings.nationwide : strings.regional) : "",
          relevant: isToday, severity: isToday ? 1 : 0,
        };
      }
      case "travel_advisory": {
        const obj = entities.travel_advisory ? hass.states[entities.travel_advisory] : null;
        if (!isAvailable(obj)) return null;
        const meta = advisoryMeta(obj.state, strings);
        const stale = obj.attributes?.stale ? ` (${strings.stale_data})` : "";
        return {
          id, entityId: entities.travel_advisory, icon: meta.icon, color: meta.color,
          label: `${strings.travel_advisory}${stale}`,
          value: meta.label,
          desc: meta.severity > 0 && cfg.show_summary !== false ? (obj.attributes?.summary || obj.attributes?.title || "") : "",
          url: meta.severity > 0 ? (obj.attributes?.url || "") : "",
          relevant: meta.severity > 0,
          severity: meta.severity > 0 ? meta.severity + 2 : 0,
        };
      }
      case "earthquake_count": {
        const obj = entities.earthquake_count ? hass.states[entities.earthquake_count] : null;
        if (!isAvailable(obj)) return null;
        const quakes = numVal(obj) || 0;
        const top = obj.attributes?.events?.[0];
        const hasQuakes = quakes > 0;
        const color = !hasQuakes ? "#2e9e5b" : top?.magnitude >= 5 ? "#dc4a3d" : "#e69500";
        const desc = hasQuakes
          ? (top ? `${strings.strongest}: M${formatNumber(top.magnitude, lang, 1)} · ${top.place || ""} (${formatNumber(top.distance_km, lang, 0)} km)` : "")
          : strings.no_quakes;
        return {
          id, entityId: entities.earthquake_count, icon: "mdi:pulse", color,
          label: strings.earthquakes,
          value: String(quakes),
          desc,
          relevant: hasQuakes,
          severity: !hasQuakes ? 0 : top?.magnitude >= 5 ? 4 : 2,
          bar: { valueText: String(quakes), percent: (quakes / 10) * 100, minLabel: "0", maxLabel: "10+" },
        };
      }
      default:
        return null;
    }
  }

  function renderEventRows(events, strings) {
    if (!events.length) return "";
    return `
      <div class="vm-rows">
        ${events.map((ev) => `
          <div class="vm-row vm-clickable" role="button" tabindex="0" data-entity-id="${esc(ev.entityId)}" style="--row-color:${esc(ev.color)};">
            <div class="vm-row-icon"><ha-icon icon="${esc(ev.icon)}"></ha-icon></div>
            <div class="vm-row-body">
              <div class="vm-row-top">
                <span class="vm-row-title">${esc(ev.label)}</span>
                <span class="vm-row-val">${esc(ev.value)}</span>
              </div>
              ${ev.desc ? `<div class="vm-row-sub">${esc(ev.desc)}</div>` : ""}
              ${ev.url ? `<a class="vm-ext-link" data-external-link href="${esc(ev.url)}" target="_blank" rel="noopener noreferrer">${esc(strings.open_source)} <ha-icon icon="mdi:open-in-new"></ha-icon></a>` : ""}
            </div>
          </div>
        `).join("")}
      </div>
    `;
  }

  class VacationModeCard extends VacationModeBaseCard {
    constructor(defaultPreset = DEFAULT_PRESET) {
      super();
      this._defaultPreset = defaultPreset;
    }

    static getConfigElement() {
      return document.createElement("vacation-mode-card-editor");
    }

    static getStubConfig(hass) {
      const devices = discoverDevices(hass);
      const p = PRESETS[DEFAULT_PRESET];
      return {
        type: "custom:vacation-mode-card",
        device_id: devices[0]?.id || "",
        preset: DEFAULT_PRESET,
        header_right_value: DEFAULT_HEADER_VALUE,
        header_right_chip: DEFAULT_HEADER_CHIP,
        chips_only_relevant: true,
        rows: [...p.rows],
        chips: [...p.chips],
        bars: [...p.bars],
        grid: [...p.grid],
      };
    }

    getCardSize() {
      const bars = getEffectiveSection(this._config, "bars", this._defaultPreset).length;
      const grid = getEffectiveSection(this._config, "grid", this._defaultPreset).length;
      const chips = getEffectiveSection(this._config, "chips", this._defaultPreset).length;
      const rows = getEffectiveSection(this._config, "rows", this._defaultPreset).length;
      return Math.max(2, 1 + (bars ? 1 : 0) + (chips ? 1 : 0) + Math.ceil(grid / 4) + Math.min(2, rows));
    }

    _resolveList(ids, hass, entities, lang, strings, cfg, smart) {
      const out = [];
      for (const id of ids) {
        const item = resolveItemData(id, hass, entities, lang, strings, cfg);
        if (!item) continue;
        if (smart && !item.relevant) continue;
        out.push(item);
      }
      return out;
    }

    _renderHeader(hass, entities, lang, strings, cfg) {
      const place = getPlaceInfo(hass, entities, cfg, strings);
      const avatarType = getEffectiveAvatarType(cfg);
      const showAvatar = avatarType !== "none";
      let avatarInner = `<div class="vm-icon-badge"><ha-icon icon="mdi:compass-outline"></ha-icon></div>`;
      let avatarEntity = entities.country || "";

      if (avatarType === "icon") {
        const iconName = cfg.avatar_icon || "mdi:compass-outline";
        avatarInner = `<div class="vm-icon-badge"><ha-icon icon="${esc(iconName)}"></ha-icon></div>`;
      } else if (avatarType === "entity") {
        const entId = cfg.avatar_entity || cfg.person_entity || "";
        const entObj = entId ? hass.states[entId] : findPersonEntity(hass, cfg);
        const pic = entObj?.attributes?.entity_picture || "";
        if (entObj) avatarEntity = entObj.entity_id;
        if (pic) {
          avatarInner = `<img src="${esc(pic)}" alt="${esc(place.title)}" />`;
        } else if (entObj?.attributes?.icon) {
          avatarInner = `<div class="vm-icon-badge"><ha-icon icon="${esc(entObj.attributes.icon)}"></ha-icon></div>`;
        } else if (place.flag) {
          avatarInner = `<span class="vm-flag">${place.flag}</span>`;
        }
      } else if (avatarType === "flag" && place.flag) {
        avatarInner = `<span class="vm-flag">${place.flag}</span>`;
      }

      const asideParts = [];
      const valueId = getEffectiveHeaderValue(cfg);
      if (valueId && valueId !== "none") {
        const item = resolveItemData(valueId, hass, entities, lang, strings, cfg);
        if (item) {
          const display = (valueId === "temperature" || valueId === "temp_max")
            ? item.value.replace(/\s+/g, "")
            : item.value;
          asideParts.push(`
            <div class="vm-temp-hero vm-clickable" role="button" tabindex="0" data-entity-id="${esc(item.entityId)}" style="padding:2px 4px;border-radius:8px;">
              ${esc(display)}
            </div>
          `);
        }
      }

      const chipId = getEffectiveHeaderChip(cfg);
      if (chipId && chipId !== "none") {
        const item = resolveItemData(chipId, hass, entities, lang, strings, cfg);
        if (item) {
          asideParts.push(`
            <div class="vm-pill vm-clickable" role="button" tabindex="0" data-entity-id="${esc(item.entityId)}" style="--pill-color:${esc(item.color || "var(--vm-accent)")};">
              <ha-icon icon="${esc(item.icon)}"></ha-icon>
              ${esc(item.chipStrong || item.value)}
            </div>
          `);
        }
      }

      return {
        noAvatar: !showAvatar,
        html: `
          <div class="vm-hero${showAvatar ? " with-avatar" : ""}">
            ${showAvatar ? `
              <div class="vm-avatar" ${avatarEntity ? `role="button" tabindex="0" data-entity-id="${esc(avatarEntity)}"` : ""}>
                ${avatarInner}
              </div>
            ` : ""}
            <div class="vm-title-block vm-clickable" role="button" tabindex="0" data-entity-id="${esc(entities.country || entities.weather || "")}" style="padding:2px 4px;border-radius:8px;">
              <div class="vm-title">${esc(place.title)}</div>
              <div class="vm-subtitle">${esc(place.subtitle)}</div>
            </div>
            ${asideParts.length ? `<div class="vm-hero-aside">${asideParts.join("")}</div>` : ""}
          </div>
        `,
      };
    }

    _renderContent(hass, entities, lang, strings) {
      const cfg = this._config || {};
      const chipsSmart = isChipsOnlyRelevant(cfg);

      const rowIds = getEffectiveSection(cfg, "rows", this._defaultPreset);
      const chipIds = getEffectiveSection(cfg, "chips", this._defaultPreset);
      const barIds = getEffectiveSection(cfg, "bars", this._defaultPreset);
      const gridIds = getEffectiveSection(cfg, "grid", this._defaultPreset);

      // Status & alert rows: always auto-hide calm/boring values
      const rowItems = this._resolveList(rowIds, hass, entities, lang, strings, cfg, true).sort((a, b) => b.severity - a.severity);
      // Quick chips: controlled by chips_only_relevant toggle
      const chipItems = this._resolveList(chipIds, hass, entities, lang, strings, cfg, chipsSmart);
      // Bars & 2-column grid: fixed values, always shown
      const barItems = this._resolveList(barIds, hass, entities, lang, strings, cfg, false).filter((i) => i.bar);
      const gridItems = this._resolveList(gridIds, hass, entities, lang, strings, cfg, false);

      const barsHtml = barItems.map((i) => renderRangeBar({
        entityId: i.entityId,
        icon: i.icon,
        label: i.bar.label || i.label,
        valueText: i.bar.valueText || i.value,
        percent: i.bar.percent,
        minLabel: i.bar.minLabel,
        maxLabel: i.bar.maxLabel,
        color: i.color,
      })).join("");

      const gridHtml = gridItems.map((i) => renderGridItem({
        entityId: i.entityId,
        icon: i.icon,
        label: i.label,
        value: i.value,
        desc: i.desc,
        iconColor: i.color,
        valueColor: i.valueColor,
      })).join("");

      const chipsHtml = chipItems.map((i) => renderChip({
        entityId: i.entityId,
        icon: i.icon,
        strong: i.chipStrong || "",
        text: i.chipText || (i.chipStrong ? "" : `${i.label}: ${i.value}`),
        color: i.color,
      })).join("");

      const header = this._renderHeader(hass, entities, lang, strings, cfg);

      return `
        <div class="vm-card-wrap${header.noAvatar ? " no-avatar" : ""}">
          <ha-card>
            ${header.html}
            ${renderEventRows(rowItems, strings)}
            ${chipsHtml ? `<div class="vm-chips">${chipsHtml}</div>` : ""}
            ${barsHtml ? `<div class="vm-bars"><div class="vm-bars-row">${barsHtml}</div></div>` : ""}
            ${gridHtml ? `<div class="vm-grid">${gridHtml}</div>` : ""}
          </ha-card>
        </div>
      `;
    }
  }

  /* ------------------------------------------------------------------ *
   *  Zero-YAML Visual UI Editor (native Home Assistant <ha-form>)      *
   * ------------------------------------------------------------------ */

  class VacationModeCardEditor extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._config = {};
      this._hass = null;
      this._form = null;
      this._lastSchemaKey = "";
    }

    setConfig(config) {
      this._config = { ...(config || {}) };
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      if (!this._form) {
        this._render();
      } else {
        this._form.hass = hass;
        const lang = getLang(hass, this._config);
        const avatarType = getEffectiveAvatarType(this._config);
        const rows = getEffectiveSection(this._config, "rows");
        const chips = getEffectiveSection(this._config, "chips");
        const hasAdvisory = rows.includes("travel_advisory");
        const hasChips = chips.length > 0;
        if (`${avatarType}:${hasAdvisory}:${hasChips}:${lang}` !== this._lastSchemaKey) {
          this._render();
        }
      }
    }

    _itemOptions(ids, strings) {
      return ids.map((id) => ({ value: id, label: getItemLabel(id, strings) }));
    }

    _buildSchema(strings, avatarType, hasAdvisory, hasChips) {
      const ed = strings.editor;
      const barOptions = this._itemOptions(BAR_ITEM_IDS, strings);
      const allOptions = this._itemOptions(ALL_ITEM_IDS, strings);
      const headerItemOptions = [
        { value: "none", label: ed.option_hidden },
        ...allOptions,
      ];

      const avatarRow = [
        {
          name: "avatar_type",
          selector: {
            select: {
              mode: "dropdown",
              options: [
                { value: "flag", label: ed.avatar_flag },
                { value: "icon", label: ed.avatar_icon_opt },
                { value: "entity", label: ed.avatar_entity_opt },
                { value: "none", label: ed.avatar_none },
              ],
            },
          },
        },
      ];
      if (avatarType === "icon") {
        avatarRow.push({ name: "avatar_icon", selector: { icon: {} } });
      } else if (avatarType === "entity") {
        avatarRow.push({ name: "avatar_entity", selector: { entity: {} } });
      }

      const headerSchema = [
        {
          type: "grid",
          schema: [
            { name: "title", selector: { text: {} } },
            { name: "subtitle", selector: { text: {} } },
          ],
        },
        avatarRow.length > 1
          ? { type: "grid", schema: avatarRow }
          : avatarRow[0],
        {
          type: "grid",
          schema: [
            {
              name: "header_right_value",
              selector: {
                select: {
                  mode: "dropdown",
                  options: headerItemOptions,
                },
              },
            },
            {
              name: "header_right_chip",
              selector: {
                select: {
                  mode: "dropdown",
                  options: headerItemOptions,
                },
              },
            },
          ],
        },
      ];

      const sectionSchema = [
        {
          name: "rows",
          selector: {
            select: {
              mode: "dropdown",
              multiple: true,
              custom_value: false,
              options: allOptions,
            },
          },
        },
      ];

      if (hasAdvisory) {
        sectionSchema.push({
          name: "show_summary",
          selector: { boolean: {} },
        });
      }

      sectionSchema.push({
        name: "chips",
        selector: {
          select: {
            mode: "dropdown",
            multiple: true,
            custom_value: false,
            options: allOptions,
          },
        },
      });

      if (hasChips) {
        sectionSchema.push({
          name: "chips_only_relevant",
          selector: { boolean: {} },
        });
      }

      sectionSchema.push(
        {
          name: "bars",
          selector: {
            select: {
              mode: "dropdown",
              multiple: true,
              custom_value: false,
              options: barOptions,
            },
          },
        },
        {
          name: "grid",
          selector: {
            select: {
              mode: "dropdown",
              multiple: true,
              custom_value: false,
              options: allOptions,
            },
          },
        }
      );

      return [
        {
          type: "grid",
          schema: [
            {
              name: "preset",
              selector: {
                select: {
                  mode: "dropdown",
                  options: [
                    { value: "overview", label: ed.view_overview },
                    { value: "weather", label: ed.view_weather },
                    { value: "details", label: ed.view_details },
                    { value: "alerts", label: ed.view_alerts },
                    { value: "empty", label: ed.view_empty },
                  ],
                },
              },
            },
            {
              name: "device_id",
              selector: {
                device: {
                  integration: PLATFORM_DOMAIN,
                },
              },
            },
          ],
        },
        {
          type: "expandable",
          title: ed.header_section,
          icon: "mdi:page-layout-header",
          expanded: true,
          schema: headerSchema,
        },
        {
          type: "expandable",
          title: ed.layout_sections,
          icon: "mdi:view-dashboard-edit-outline",
          expanded: true,
          schema: sectionSchema,
        },
      ];
    }

    _buildFormData() {
      const cfg = this._config || {};
      const avatarType = getEffectiveAvatarType(cfg);
      const data = {
        preset: getEffectivePreset(cfg),
        device_id: cfg.device_id || undefined,
        title: cfg.title || "",
        subtitle: cfg.subtitle || "",
        avatar_type: avatarType,
        header_right_value: getEffectiveHeaderValue(cfg),
        header_right_chip: getEffectiveHeaderChip(cfg),
        rows: getEffectiveSection(cfg, "rows"),
        chips: getEffectiveSection(cfg, "chips"),
        bars: getEffectiveSection(cfg, "bars"),
        grid: getEffectiveSection(cfg, "grid"),
      };
      if (avatarType === "icon") {
        data.avatar_icon = cfg.avatar_icon || "";
      } else if (avatarType === "entity") {
        data.avatar_entity = cfg.avatar_entity || cfg.person_entity || undefined;
      }
      if (data.rows.includes("travel_advisory")) {
        data.show_summary = cfg.show_summary !== false;
      }
      if (data.chips.length > 0) {
        data.chips_only_relevant = isChipsOnlyRelevant(cfg);
      }
      return data;
    }

    _computeLabel(schemaItem, strings) {
      const ed = strings.editor;
      const map = {
        preset: ed.preset,
        device_id: ed.device,
        avatar_type: ed.avatar_type,
        avatar_icon: ed.avatar_icon,
        avatar_entity: ed.avatar_entity,
        header_right_value: ed.header_right_value,
        header_right_chip: ed.header_right_chip,
        title: ed.title,
        subtitle: ed.subtitle,
        rows: ed.section_rows,
        show_summary: ed.show_summary,
        chips: ed.section_chips,
        chips_only_relevant: ed.chips_only_relevant,
        bars: ed.section_bars,
        grid: ed.section_grid,
      };
      return map[schemaItem.name] || schemaItem.name;
    }

    _computeHelper(schemaItem, strings) {
      const ed = strings.editor;
      const map = {
        preset: ed.preset_helper,
        device_id: ed.device_auto,
        rows: ed.section_rows_helper,
        chips: ed.section_chips_helper,
        chips_only_relevant: ed.chips_only_relevant_helper,
        bars: ed.section_bars_helper,
        grid: ed.section_grid_helper,
      };
      return map[schemaItem.name];
    }

    _handleValueChanged(ev) {
      ev.stopPropagation();
      const val = ev.detail?.value || {};
      const prevPreset = getEffectivePreset(this._config);
      const nextPreset = normalizePreset(val.preset || prevPreset);
      const next = { ...this._config };
      delete next.view;
      delete next.header_style;

      next.preset = nextPreset;

      // Changing the preset applies that preset's default section items
      if (nextPreset !== prevPreset) {
        const p = PRESETS[nextPreset];
        next.rows = [...p.rows];
        next.chips = [...p.chips];
        next.bars = [...p.bars];
        next.grid = [...p.grid];
      } else {
        if (Array.isArray(val.rows)) next.rows = val.rows;
        if (Array.isArray(val.chips)) next.chips = val.chips;
        if (Array.isArray(val.bars)) next.bars = val.bars;
        if (Array.isArray(val.grid)) next.grid = val.grid;
      }

      if (val.device_id) next.device_id = val.device_id;
      else delete next.device_id;

      if (val.title && String(val.title).trim()) next.title = val.title;
      else delete next.title;

      if (val.subtitle && String(val.subtitle).trim()) next.subtitle = val.subtitle;
      else delete next.subtitle;

      if (VALID_AVATAR_TYPES.includes(val.avatar_type)) {
        next.avatar_type = val.avatar_type;
        delete next.show_person_photo;
      }
      const effectiveAvatar = getEffectiveAvatarType(next);
      if (effectiveAvatar === "icon") {
        if (val.avatar_icon) next.avatar_icon = val.avatar_icon;
        else if (val.avatar_icon === "") delete next.avatar_icon;
      } else if (effectiveAvatar === "entity") {
        if (val.avatar_entity) {
          next.avatar_entity = val.avatar_entity;
          delete next.person_entity;
        } else if (val.avatar_entity === "" || ("avatar_entity" in val && !val.avatar_entity)) {
          delete next.avatar_entity;
          delete next.person_entity;
        }
      }

      if (typeof val.header_right_value === "string" && val.header_right_value) {
        next.header_right_value = val.header_right_value;
        delete next.header_aside;
      }
      if (typeof val.header_right_chip === "string" && val.header_right_chip) {
        next.header_right_chip = val.header_right_chip;
        delete next.header_aside;
      }

      if (val.chips_only_relevant !== undefined) {
        next.chips_only_relevant = Boolean(val.chips_only_relevant);
        delete next.only_relevant;
      }
      if (val.show_summary !== undefined) next.show_summary = Boolean(val.show_summary);

      this._config = next;
      this.dispatchEvent(
        new CustomEvent("config-changed", {
          detail: { config: this._config },
          bubbles: true,
          composed: true,
        })
      );

      if (this._form) {
        const lang = getLang(this._hass, this._config);
        const avatarType = getEffectiveAvatarType(this._config);
        const hasAdvisory = getEffectiveSection(this._config, "rows").includes("travel_advisory");
        const hasChips = getEffectiveSection(this._config, "chips").length > 0;
        const key = `${avatarType}:${hasAdvisory}:${hasChips}:${lang}`;
        if (key !== this._lastSchemaKey) {
          this._render();
        } else {
          this._form.data = this._buildFormData();
        }
      }
    }

    _render() {
      if (!this.shadowRoot || !this._hass) return;
      const lang = getLang(this._hass, this._config);
      const strings = t(lang);
      const avatarType = getEffectiveAvatarType(this._config);
      const hasAdvisory = getEffectiveSection(this._config, "rows").includes("travel_advisory");
      const hasChips = getEffectiveSection(this._config, "chips").length > 0;
      const schemaKey = `${avatarType}:${hasAdvisory}:${hasChips}:${lang}`;

      if (!this._form) {
        const style = document.createElement("style");
        style.textContent = ":host { display: block; } ha-form { display: block; }";
        const form = document.createElement("ha-form");
        form.addEventListener("value-changed", (ev) => this._handleValueChanged(ev));
        this.shadowRoot.innerHTML = "";
        this.shadowRoot.appendChild(style);
        this.shadowRoot.appendChild(form);
        this._form = form;
      }

      this._form.hass = this._hass;
      this._form.computeLabel = (schema) => this._computeLabel(schema, strings);
      this._form.computeHelper = (schema) => this._computeHelper(schema, strings);

      if (this._lastSchemaKey !== schemaKey) {
        this._form.schema = this._buildSchema(strings, avatarType, hasAdvisory, hasChips);
        this._lastSchemaKey = schemaKey;
      }
      this._form.data = this._buildFormData();
    }
  }

  /* ------------------------------------------------------------------ *
   *  Register Single Clean Card + Silent Back-Compat Aliases           *
   * ------------------------------------------------------------------ */

  if (!customElements.get("vacation-mode-card-editor")) {
    customElements.define("vacation-mode-card-editor", VacationModeCardEditor);
  }
  if (!customElements.get("vacation-mode-card")) {
    customElements.define("vacation-mode-card", VacationModeCard);
  }

  // Silent back-compat aliases for previously added dashboard cards
  const LEGACY_ALIASES = {
    "vacation-mode-overview-card": "overview",
    "vacation-mode-weather-card": "weather",
    "vacation-mode-facts-card": "details",
    "vacation-mode-nature-card": "weather",
    "vacation-mode-status-card": "alerts",
  };
  for (const [tag, preset] of Object.entries(LEGACY_ALIASES)) {
    if (!customElements.get(tag)) {
      customElements.define(tag, class extends VacationModeCard {
        constructor() { super(preset); }
      });
    }
  }

  window.customCards = window.customCards || [];
  // Keep only the single unified card in the Lovelace card picker
  window.customCards = window.customCards.filter((c) => !LEGACY_ALIASES[c.type]);
  if (!window.customCards.some((c) => c.type === "vacation-mode-card")) {
    window.customCards.push({
      type: "vacation-mode-card",
      name: "Vacation Mode",
      description: "Modulare Reise-Karte mit Vorlagen und frei konfigurierbaren Bereichen (Balken, 2-Spalten-Raster, Chips, Hinweiszeilen).",
      preview: true,
    });
  }
})();
