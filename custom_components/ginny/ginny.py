"""Async client for the Ginny generator's Bottle web server.

The integration is configured with a single base URL (http or https) that
reaches the generator control server. By default that is the nginx reverse
proxy at https://ginny.approximately.ca, which forwards to the Pi's Bottle
server (http://generator.approximately.ca:8080) — but any reachable URL works.

Endpoints (relative to the base URL):
  GET  /        HTML page with <div id='status'>Running|Stopped</div>
  POST /toggle  {"ok": true} - flips the relay (no start/stop distinction)
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urljoin

import aiohttp

_LOGGER = logging.getLogger(__name__)

CONF_URL = "url"
DEFAULT_URL = "https://ginny.approximately.ca"

# The Bottle template renders exactly:  <div id='status'>Running</div>
# or                                    <div id='status'>Stopped</div>
STATUS_RE = re.compile(r"id='status'>(Running|Stopped)<")


def normalize_base_url(url: str) -> str:
    """Strip whitespace and ensure the base URL ends with a single slash."""
    url = url.strip()
    if not url.endswith("/"):
        url = url + "/"
    return url


class GinnyApi:
    """Thin async client for the generator's control server."""

    def __init__(self, session: aiohttp.ClientSession, base_url: str) -> None:
        self._session = session
        self._base = normalize_base_url(base_url)

    @property
    def base_url(self) -> str:
        return self._base

    async def get_status(self) -> bool | None:
        """Return True if running, False if stopped, None on read failure."""
        try:
            async with self._session.get(
                self._base, timeout=aiohttp.ClientTimeout(total=8)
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
                urljoin(self._base, "toggle"),
                timeout=aiohttp.ClientTimeout(total=8),
            ) as resp:
                return resp.status == 200
        except aiohttp.ClientError as err:
            _LOGGER.warning("Ginny toggle failed at %s: %s", self._base, err)
            return False
