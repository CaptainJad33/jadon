"""Data coordinator and API client for Jadon."""
from __future__ import annotations

import asyncio
import logging

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_TOKEN, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class InvalidAuth(Exception):
    """Raised when the API token is rejected."""


class CannotConnect(Exception):
    """Raised when the API cannot be reached."""


class JadonApiClient:
    """Small authenticated client for the read-only Jadon endpoint."""

    def __init__(self, hass: HomeAssistant, url: str, token: str) -> None:
        self.hass = hass
        self.url = url
        self.token = token

    async def async_get_data(self) -> dict:
        """Fetch and validate the Jadon API response."""
        timeout = aiohttp.ClientTimeout(total=15)
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(self.url, headers=headers, timeout=timeout) as response:
                if response.status in (401, 403):
                    raise InvalidAuth
                if response.status != 200:
                    raise CannotConnect(f"Jadon API returned HTTP {response.status}")
                payload = await response.json(content_type=None)
        except InvalidAuth:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise CannotConnect from err

        required = (
            "online_count",
            "online_users",
            "players_count",
            "games_count",
            "scores_count",
            "latest_scores",
            "games",
        )
        if not isinstance(payload, dict) or payload.get("ok") is not True:
            raise CannotConnect("Invalid Jadon API response")
        if any(key not in payload for key in required):
            raise CannotConnect("Jadon API response is missing required fields")
        return payload


class JadonCoordinator(DataUpdateCoordinator):
    """Coordinate Jadon data updates."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.client = JadonApiClient(hass, entry.data[CONF_URL], entry.data[CONF_TOKEN])
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )

    async def _async_update_data(self) -> dict:
        try:
            return await self.client.async_get_data()
        except InvalidAuth as err:
            raise UpdateFailed("Le jeton API Jadon est refusé") from err
        except CannotConnect as err:
            raise UpdateFailed(f"Impossible de joindre Jadon : {err}") from err
