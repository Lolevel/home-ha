"""Buttons, one per trigger in the home app (NFC tag, washing machine done, ...)."""

from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import HomeAppError
from .const import DOMAIN, EVENT_TRIGGER_RAN
from .coordinator import HomeAppConfigEntry, HomeAppCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HomeAppConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    # Triggers created in the app show up here without reloading the integration.
    @callback
    def add_new_triggers() -> None:
        new = [slug for slug in coordinator.data.triggers if slug not in known]
        known.update(new)
        if new:
            async_add_entities(HomeAppTriggerButton(coordinator, slug) for slug in new)

    add_new_triggers()
    entry.async_on_unload(coordinator.async_add_listener(add_new_triggers))


class HomeAppTriggerButton(CoordinatorEntity[HomeAppCoordinator], ButtonEntity):
    """Pressing it runs the trigger in the app, e.g. from an automation or a HA NFC tag."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:gesture-tap-button"

    def __init__(self, coordinator: HomeAppCoordinator, slug: str) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._slug = slug
        self._attr_unique_id = f"{entry_id}_trigger_{slug}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="home",
            manufacturer="home",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def name(self) -> str:
        return self.coordinator.data.triggers[self._slug].name

    @property
    def available(self) -> bool:
        # A trigger deleted in the app stays around as unavailable until you remove it.
        return super().available and self._slug in self.coordinator.data.triggers

    async def async_press(self) -> None:
        try:
            result = await self.coordinator.api.run_trigger(self._slug)
        except HomeAppError as err:
            raise HomeAssistantError(f"home: {err}") from err

        message = (result or {}).get("message", "")
        _LOGGER.debug("Trigger %s: %s", self._slug, message)
        # Lets automations react to the app's answer, e.g. to show it as a notification.
        self.hass.bus.async_fire(
            EVENT_TRIGGER_RAN, {"trigger": self._slug, "name": self.name, "message": message}
        )
        await self.coordinator.async_request_refresh()
