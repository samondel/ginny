"""Config flow for the Ginny generator integration."""

from __future__ import annotations

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN, NAME
from .ginny import CONF_HOST, CONF_PORT, DEFAULT_PORT, STATUS_RE


async def async_validate_input(host: str, port: int) -> dict:
    """Check we can reach the Pi and parse its status page.

    Raises ConfigEntryError (shown to the user in the config UI) on failure.
    """
    try:
        timeout = aiohttp.ClientTimeout(total=8)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"http://{host}:{port}/") as resp:
                if resp.status != 200:
                    raise ValueError(f"HTTP {resp.status}")
                html = await resp.text()
    except (aiohttp.ClientError, ValueError, OSError) as err:
        raise config_entries.ConfigEntryError(f"Cannot reach {host}:{port} — {err}")

    if not STATUS_RE.search(html):
        raise config_entries.ConfigEntryError(
            "Reached the server but didn't find a Ginny status page. "
            "Is this the generator Pi?"
        )
    return {CONF_HOST: host, CONF_PORT: port}


class GinnyFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for the Ginny generator."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = int(user_input[CONF_PORT])
            try:
                data = await async_validate_input(host, port)
                await self.async_set_unique_id(f"{host}:{port}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=NAME, data=data)
            except config_entries.ConfigEntryError as err:
                errors["base"] = str(err)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default="generator.approximately.ca"): str,
                    vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
                }
            ),
            errors=errors,
        )
