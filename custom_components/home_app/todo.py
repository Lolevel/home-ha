"""To-do entities, one per list in the home app."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import HomeAppConfigEntry, HomeAppCoordinator

BASIC_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
)
DETAIL_FEATURES = (
    TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HomeAppConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    # New projects in the app become new lists here without reloading the integration.
    @callback
    def add_new_lists() -> None:
        new = [list_id for list_id in coordinator.data.lists if list_id not in known]
        known.update(new)
        if new:
            async_add_entities(HomeAppTodoList(coordinator, list_id) for list_id in new)

    add_new_lists()
    entry.async_on_unload(coordinator.async_add_listener(add_new_lists))


class HomeAppTodoList(CoordinatorEntity[HomeAppCoordinator], TodoListEntity):
    """A list from the home app, e.g. "Aufgaben" or "Einkaufsliste"."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HomeAppCoordinator, list_id: str) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._list_id = list_id
        self._attr_unique_id = f"{entry_id}_{list_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="home",
            manufacturer="home",
            entry_type=DeviceEntryType.SERVICE,
        )
        details = coordinator.data.lists[list_id].details
        self._attr_supported_features = BASIC_FEATURES | (DETAIL_FEATURES if details else 0)

    @property
    def name(self) -> str:
        return self.coordinator.data.lists[self._list_id].name

    @property
    def available(self) -> bool:
        # A deleted project's list stays around as unavailable until you remove it.
        return super().available and self._list_id in self.coordinator.data.lists

    @property
    def todo_items(self) -> list[TodoItem] | None:
        data = self.coordinator.data.lists.get(self._list_id)
        if data is None:
            return None
        return [
            TodoItem(
                uid=item["uid"],
                summary=item["summary"],
                status=TodoItemStatus(item["status"]),
                due=_parse_due(item.get("due")),
                description=item.get("description"),
            )
            for item in data.items
        ]

    # After a change made in Home Assistant, refresh at once instead of waiting for the next poll,
    # so the list shows the app's view (e.g. parsed dates) right away.
    async def async_create_todo_item(self, item: TodoItem) -> None:
        payload = {key: value for key, value in _payload(item).items() if value is not None}
        await self.coordinator.api.create(self._list_id, payload)
        await self.coordinator.async_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        # Home Assistant always hands over the complete item, so None really means "cleared".
        await self.coordinator.api.update(self._list_id, item.uid, _payload(item))
        await self.coordinator.async_refresh()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        for uid in uids:
            await self.coordinator.api.delete(self._list_id, uid)
        await self.coordinator.async_refresh()


def _parse_due(value: str | None) -> date | datetime | None:
    if not value:
        return None
    if "T" in value:
        return datetime.fromisoformat(value)
    return date.fromisoformat(value)


def _payload(item: TodoItem) -> dict[str, Any]:
    due = item.due
    if isinstance(due, datetime) and due.tzinfo is None:
        due = due.replace(tzinfo=dt_util.get_default_time_zone())
    return {
        "summary": item.summary,
        # TodoItemStatus is a StrEnum, but Home Assistant sometimes passes a plain string.
        "status": str(item.status) if item.status else None,
        "due": due.isoformat() if due else None,
        "description": item.description,
    }
