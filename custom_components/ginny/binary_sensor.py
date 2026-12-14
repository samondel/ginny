"""Binary sensor for the Ginny generator's running state."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, NAME
from .ginny import GinnyApi  # noqa: F401 - for type clarity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Ginny running-state binary sensor from a config entry."""
    api: GinnyApi = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GinnyRunningSensor(api, entry.title)])


class GinnyRunningSensor(BinarySensorEntity):
    """Reports whether the Ginny generator is currently running."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_should_poll = True
    _attr_poll_interval = timedelta(seconds=10)
    _attr_icon = "mdi:generator"
    _attr_is_on = None

    def __init__(self, api: GinnyApi, title: str) -> None:
        super().__init__()
        self._api = api
        self._attr_name = f"{title} running"
        self._attr_unique_id = f"{DOMAIN}-running"

    async def async_added_to_hass(self) -> None:
        """Trigger an initial update on add."""
        await super().async_added_to_hass()

    async def async_update(self) -> None:
        """Poll the generator status endpoint."""
        status = await self._api.get_status()
        running = status["generator"]
        self._attr_available = running is not None
        if running is not None:
            self._attr_is_on = running
