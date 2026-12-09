"""Switch platform: the on/off settings of HD, 4K and Solo."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from aiodreamscreen import DreamScreenState, Toggle

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity, dreamscreen_command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class DreamScreenSwitchDescription(SwitchEntityDescription):
    """Maps a switch to a toggle of the device."""

    toggle: Toggle
    value_fn: Callable[[DreamScreenState], bool | None]


SWITCHES: tuple[DreamScreenSwitchDescription, ...] = (
    DreamScreenSwitchDescription(
        key="hdr_tone_remapping",
        translation_key="hdr_tone_remapping",
        toggle=Toggle.HDR_TONE_REMAPPING,
        value_fn=lambda s: s.hdr_tone_remapping,
    ),
    DreamScreenSwitchDescription(
        key="color_boost",
        translation_key="color_boost",
        toggle=Toggle.COLOR_BOOST,
        value_fn=lambda s: s.color_boost,
    ),
    DreamScreenSwitchDescription(
        key="letterboxing",
        translation_key="letterboxing",
        toggle=Toggle.LETTERBOXING,
        value_fn=lambda s: s.letterboxing,
    ),
    DreamScreenSwitchDescription(
        key="pillarboxing",
        translation_key="pillarboxing",
        toggle=Toggle.PILLARBOXING,
        value_fn=lambda s: s.pillarboxing,
    ),
    DreamScreenSwitchDescription(
        key="cec_power",
        translation_key="cec_power",
        toggle=Toggle.CEC_POWER,
        value_fn=lambda s: s.cec_power,
    ),
    DreamScreenSwitchDescription(
        key="cec_switching",
        translation_key="cec_switching",
        toggle=Toggle.CEC_SWITCHING,
        value_fn=lambda s: s.cec_switching,
    ),
    DreamScreenSwitchDescription(
        key="cec_passthrough",
        translation_key="cec_passthrough",
        toggle=Toggle.CEC_PASSTHROUGH,
        value_fn=lambda s: s.cec_passthrough,
    ),
    DreamScreenSwitchDescription(
        key="usb_power",
        translation_key="usb_power",
        toggle=Toggle.USB_POWER,
        value_fn=lambda s: s.usb_power,
    ),
    DreamScreenSwitchDescription(
        key="indicator_light_auto_off",
        translation_key="indicator_light_auto_off",
        toggle=Toggle.INDICATOR_LIGHT_AUTO_OFF,
        value_fn=lambda s: s.indicator_light_auto_off,
    ),
    DreamScreenSwitchDescription(
        key="hpd",
        translation_key="hpd",
        toggle=Toggle.HPD,
        value_fn=lambda s: s.hpd,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up switches for the settings the device reports."""
    coordinator = entry.runtime_data
    async_add_entities(
        DreamScreenSwitch(coordinator, description)
        for description in SWITCHES
        if description.value_fn(coordinator.data) is not None
    )


class DreamScreenSwitch(DreamScreenEntity, SwitchEntity):
    """An on/off setting."""

    entity_description: DreamScreenSwitchDescription
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: DreamScreenCoordinator,
        description: DreamScreenSwitchDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the setting."""
        return self.entity_description.value_fn(self.coordinator.data)

    @dreamscreen_command
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the setting."""
        await self.coordinator.device.async_set_toggle(
            self.entity_description.toggle, enabled=True
        )

    @dreamscreen_command
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the setting."""
        await self.coordinator.device.async_set_toggle(
            self.entity_description.toggle, enabled=False
        )
