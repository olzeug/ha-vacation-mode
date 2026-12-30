"""Frontend asset registration for Vacation Mode custom Lovelace cards."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STATIC_URL_PREFIX = f"/{DOMAIN}_static"
CARDS_FILENAME = "vacation-mode-cards.js"
CARDS_URL = f"{STATIC_URL_PREFIX}/{CARDS_FILENAME}"
WWW_DIR = Path(__file__).parent / "www"
MANIFEST_PATH = Path(__file__).parent / "manifest.json"
_DATA_KEY_REGISTERED = f"{DOMAIN}_frontend_registered"


def _read_version() -> str:
    """Read the integration version from manifest.json for cache busting."""
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        version = manifest.get("version")
        if isinstance(version, str) and version:
            return version
    except (OSError, ValueError):
        _LOGGER.debug("Could not read version from manifest.json", exc_info=True)
    return "0"


def _cards_url_with_version() -> str:
    """Return the versioned static URL for the custom Lovelace cards bundle."""
    return f"{CARDS_URL}?v={_read_version()}"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve and register the Vacation Mode custom Lovelace cards once."""
    if hass.data.get(_DATA_KEY_REGISTERED):
        return

    cards_path = WWW_DIR / CARDS_FILENAME
    if not cards_path.is_file():
        _LOGGER.debug("Custom cards bundle not found at %s", cards_path)
        return

    http: Any = getattr(hass, "http", None)
    if http is None:
        _LOGGER.debug("HTTP component not loaded; skipping card registration")
        return

    url = _cards_url_with_version()

    try:
        from homeassistant.components.http import StaticPathConfig

        await http.async_register_static_paths(
            [
                StaticPathConfig(
                    url_path=STATIC_URL_PREFIX,
                    path=str(WWW_DIR),
                    cache_headers=False,
                )
            ]
        )
    except (ImportError, AttributeError):
        # Fallback for older Home Assistant cores without StaticPathConfig.
        http.register_static_path(STATIC_URL_PREFIX, str(WWW_DIR), cache_headers=False)

    try:
        from homeassistant.components.frontend import add_extra_js_url

        add_extra_js_url(hass, url)
    except (ImportError, AttributeError):
        _LOGGER.debug(
            "Frontend component unavailable; custom card URL %s not auto-added",
            url,
        )
        return

    hass.data[_DATA_KEY_REGISTERED] = True
    _LOGGER.debug("Registered Vacation Mode Lovelace cards at %s", url)
