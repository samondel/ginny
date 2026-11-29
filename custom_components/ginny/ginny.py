"""Async client for the Ginny generator Pi's Bottle web server.

Endpoints:
  GET  /        HTML page with <div id='status'>Running|Stopped</div>
  POST /toggle  {"ok": true} - flips the relay (no start/stop distinction)
"""

from __future__ import annotations

import logging
import re

import aiohttp

_LOGGER = logging.getLogger(__name__)

CONF_HOST = "host"
CONF_PORT = "port"
DEFAULT_PORT = 8080

# The Bottle template renders exactly:  <div id='status'>Running</div>
# or                                    <div id='status'>Stopped</div>
STATUS_RE = re.compile(r"id='status'>(Running|Stopped)<")


class GinnyApi:
    """Thin async client for the generator Pi's Bottle server."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int) -> None:
        self._session = session
        self._base = f"http://{host}:{port}"

    @property
    def base_url(self) -> str:
        return self._base

    async def get_status(self) -> bool | None:
        """Return True if running, False if stopped, None on read failure."""
        try:
            async with self._session.get(
                f"{self._base}/", timeout=aiohttp.ClientTimeout(total=8)
            ) as resp:
                if resp.status != 200:
                    _LOGGER.warning("Ginny status endpoint returned %s", resp.status)
                    return None
                html = await resp.text()
        except aiohttp.ClientError as err:
            _LOGGER.warning("Could not reach Ginny at %s: %s", self._base, err)
            return None

        match = STATUS_RE.search(html)
        if not match:
            _LOGGER.warning("Ginny status not found in page (server changed?)")
            return None
        return match.group(1) == "Running"

    async def toggle(self) -> bool:
        """Flip the relay. Returns True on success."""
        try:
            async with self._session.post(
                f"{self._base}/toggle",
                timeout=aiohttp.ClientTimeout(total=8),
            ) as resp:
                return resp.status == 200
        except aiohttp.ClientError as err:
            _LOGGER.warning("Ginny toggle failed at %s: %s", self._base, err)
            return False
