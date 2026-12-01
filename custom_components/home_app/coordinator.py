"""Keeps all lists and triggers of the home app in sync by polling."""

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


@dataclass
class TriggerData:
    """A trigger from the app (NFC tag, appliance), shown as a button."""

    name: str
    action: str


@dataclass
class HomeAppData:
    lists: dict[str, TodoListData]
    triggers: dict[str, TriggerData]


type HomeAppConfigEntry = ConfigEntry[HomeAppCoordinator]


class HomeAppCoordinator(DataUpdateCoordinator[HomeAppData]):
    """Fetches every list with its items, and the triggers, in one go."""

    def __init__(self, hass: HomeAssistant, entry: HomeAppConfigEntry, api: HomeAppApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> HomeAppData:
        try:
            lists = await self.api.lists()
            all_items = await asyncio.gather(*(self.api.items(entry["id"]) for entry in lists))
            triggers = await self._triggers()
        except HomeAppAuthError as err:
            raise ConfigEntryAuthFailed("Token is no longer valid") from err
        except HomeAppError as err:
            raise UpdateFailed(str(err)) from err

        return HomeAppData(
            lists={
                entry["id"]: TodoListData(name=entry["name"], details=entry["details"], items=items)
                for entry, items in zip(lists, all_items, strict=True)
            },
            triggers={
                entry["slug"]: TriggerData(name=entry["name"], action=entry["action"])
                for entry in triggers
            },
        )

    async def _triggers(self) -> list[dict[str, Any]]:
        # Older tokens were created before triggers existed; they simply get no buttons.
        try:
            return await self.api.triggers()
        except HomeAppAuthError:
            return []
