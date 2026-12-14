"""Switch entity for toggling the Ginny generator on/off.

Because the Pi only exposes a *toggle* endpoint (no start/stop), the switch
tracks its own desired state locally and verifies it against the sensor's
reading after each toggle. This keeps HA's switch state honest even though
the underlying hardware is a simple relay flip.
"""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, NAME
from .ginny import GinnyApi  # noqa: F401


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Ginny on/off switch from a config entry."""
    api: GinnyApi = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GinnySwitch(api, entry.title)])


class GinnySwitch(SwitchEntity):
    """Turns Ginny on or off by toggling the generator relay."""

    _attr_should_poll = True  # resync periodically in case the Pi flips on its own
    _attr_poll_interval = timedelta(minutes=1)
    _attr_icon = "mdi:power-switch"

    def __init__(self, api: GinnyApi, title: str) -> None:
        super().__init__()
        self._api = api
        self._attr_name = title
        self._attr_unique_id = f"{DOMAIN}-switch"
        # Local best-known state. Initialized from the first status poll.
        self._state: bool | None = None

    async def async_added_to_hass(self) -> None:
        """Sync local state with the real generator on first add."""
        await super().async_added_to_hass()
        await self._sync_from_pi()

    @property
    def is_on(self) -> bool | None:
        return self._state

    async def _sync_from_pi(self) -> None:
        """Read the real state from the Pi and adopt it locally."""
        status = await self._api.get_status()
        if status["relay"] is not None:
            self._state = status["relay"]
            self._attr_available = True
        else:
            self._attr_available = False
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        if self._state is None or self._state:
            # Already on (or unknown) — don't blindly toggle.
            if self._state:
                return
            # Unknown state: sync first so we don't flip the wrong way.
            await self._sync_from_pi()
            if self._state:
                return
        ok = await self._api.toggle()
        await self._sync_from_pi()
        # If the toggle didn't stick (e.g. Pi rejected it), state is whatever
        # the Pi reports. Nothing more to do.

    async def async_turn_off(self, **kwargs) -> None:
        if self._state is None or not self._state:
            if not self._state:
                return
            await self._sync_from_pi()
            if not self._state:
                return
        ok = await self._api.toggle()
        await self._sync_from_pi()

    async def async_update(self) -> None:
        """Periodic resync so local state doesn't drift from reality."""
        await self._sync_from_pi()
