"""Binary sensor platform: signal on the HDMI inputs."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one sensor per HDMI input."""
    coordinator = entry.runtime_data
    if coordinator.data.hdmi_active_channels is None:
        return
    async_add_entities(DreamScreenHdmiSignal(coordinator, index) for index in range(3))


class DreamScreenHdmiSignal(DreamScreenEntity, BinarySensorEntity):
    """Whether an HDMI input carries a valid signal."""

    _attr_translation_key = "hdmi_signal"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: DreamScreenCoordinator, index: int) -> None:
        """Initialize."""
        super().__init__(coordinator, f"hdmi_{index + 1}_signal")
        self._index = index
        self._attr_translation_placeholders = {"number": str(index + 1)}

    @property
    def is_on(self) -> bool | None:
        """Return True if the input has a signal."""
        return self.coordinator.data.hdmi_input_active(self._index)
