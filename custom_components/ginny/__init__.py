"""Ginny backup generator integration for Home Assistant.

Talks to the Bottle web server on the generator's Raspberry Pi
(generator.approximately.ca, port 8080):

  GET  /        HTML page with <div id='status'>Running|Stopped</div>
  POST /toggle  {"ok": true} - flips the relay

Fail-safe relay: open (pin hi) = generator stopped, closed (pin lo) = running.
So "Running" in the HTML means the relay is closed and Ginny is generating.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryAuthFailed
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN
from .ginny import CONF_HOST, CONF_PORT, GinnyApi

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    session = async_get_clientsession(hass)
    api = GinnyApi(session, entry.data[CONF_HOST], entry.data[CONF_PORT])

    # Sanity check: make sure we can actually reach the Pi before registering
    status = await api.get_status()
    if status is None:
        raise ConfigEntryAuthFailed(
            f"Could not reach Ginny generator at "
            f"{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}"
        )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = api
    await hass.config_entries.async_forward_entry_setups(
        entry, ["binary_sensor", "switch"]
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, ["binary_sensor", "switch"]
    )
    if unload_ok:
        del hass.data[DOMAIN][entry.entry_id]
    return unload_ok
