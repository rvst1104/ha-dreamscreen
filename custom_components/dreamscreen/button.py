"""Button platform: restart."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity, dreamscreen_command

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the restart button."""
    async_add_entities([DreamScreenRestartButton(entry.runtime_data)])


class DreamScreenRestartButton(DreamScreenEntity, ButtonEntity):
    """Restart the device."""

    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: DreamScreenCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "restart")

    @dreamscreen_command
    async def async_press(self) -> None:
        """Restart."""
        await self.coordinator.device.async_restart()
