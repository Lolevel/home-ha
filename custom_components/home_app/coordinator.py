"""Keeps all lists of the home app in sync by polling."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HomeAppApi, HomeAppAuthError, HomeAppError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


@dataclass
class TodoListData:
    """One list as the app reports it."""

    name: str
    details: bool
    items: list[dict[str, Any]]


type HomeAppConfigEntry = ConfigEntry[HomeAppCoordinator]


class HomeAppCoordinator(DataUpdateCoordinator[dict[str, TodoListData]]):
    """Fetches every list and its items in one go."""

    def __init__(self, hass: HomeAssistant, entry: HomeAppConfigEntry, api: HomeAppApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, TodoListData]:
        try:
            lists = await self.api.lists()
            all_items = await asyncio.gather(*(self.api.items(entry["id"]) for entry in lists))
        except HomeAppAuthError as err:
            raise ConfigEntryAuthFailed("Token is no longer valid") from err
        except HomeAppError as err:
            raise UpdateFailed(str(err)) from err

        return {
            entry["id"]: TodoListData(name=entry["name"], details=entry["details"], items=items)
            for entry, items in zip(lists, all_items, strict=True)
        }
