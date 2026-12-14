"""Config flow for the Ginny generator integration.

Takes a single base URL (http or https) that reaches the generator's control
server — e.g. the nginx reverse proxy at https://ginny.approximately.ca.
"""

from __future__ import annotations

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, NAME
from .ginny import CONF_URL, DEFAULT_URL, GENERATOR_RE, RELAY_RE, normalize_base_url


async def async_validate_input(hass, url: str) -> dict:
    """Check we can reach the server and parse its status page.

    Raises ConfigEntryError (shown to the user in the config UI) on failure.
    """
    base = normalize_base_url(url)
    try:
        session = async_get_clientsession(hass)
        timeout = aiohttp.ClientTimeout(total=8)
        async with session.get(base, timeout=timeout) as resp:
            if resp.status != 200:
                raise ValueError(f"HTTP {resp.status}")
            html = await resp.text()
    except (aiohttp.ClientError, ValueError, OSError) as err:
        raise config_entries.ConfigEntryError(f"Cannot reach {base} — {err}")

    if not GENERATOR_RE.search(html) or not RELAY_RE.search(html):
        raise config_entries.ConfigEntryError(
            "Reached the server but didn't find a Ginny status page. "
            "Is this the generator control URL?"
        )
    return {CONF_URL: base}


class GinnyFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for the Ginny generator."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            url = normalize_base_url(user_input[CONF_URL])
            try:
                data = await async_validate_input(self.hass, url)
                # Unique per host so re-adding the same server is detected.
                from urllib.parse import urlparse
                host = urlparse(url).netloc
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=NAME, data=data)
            except config_entries.ConfigEntryError as err:
                errors["base"] = str(err)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default=DEFAULT_URL): str,
                }
            ),
            errors=errors,
        )
