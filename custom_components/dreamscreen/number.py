"""Number platform: picture tuning values."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from aiodreamscreen import DreamScreenDevice, DreamScreenState

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity, dreamscreen_command

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class DreamScreenNumberDescription(NumberEntityDescription):
    """Maps a number to a state field and a setter."""

    value_fn: Callable[[DreamScreenState], int | None]
    set_fn: Callable[[DreamScreenDevice, DreamScreenState, int], Awaitable[None]]


def _channel(index: int) -> Callable[[DreamScreenState], int | None]:
    def _value(state: DreamScreenState) -> int | None:
        return None if state.saturation is None else state.saturation[index]

    return _value


def _set_channel(
    index: int,
) -> Callable[[DreamScreenDevice, DreamScreenState, int], Awaitable[None]]:
    def _set(
        device: DreamScreenDevice, state: DreamScreenState, value: int
    ) -> Awaitable[None]:
        rgb = list(state.saturation or (255, 255, 255))
        rgb[index] = value
        return device.async_set_saturation(rgb)

    return _set


NUMBERS: tuple[DreamScreenNumberDescription, ...] = (
    DreamScreenNumberDescription(
        key="video_frame_delay",
        translation_key="video_frame_delay",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        value_fn=lambda s: s.video_frame_delay,
        set_fn=lambda d, _s, v: d.async_set_video_frame_delay(v),
    ),
    DreamScreenNumberDescription(
        key="fade_rate",
        translation_key="fade_rate",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        value_fn=lambda s: s.fade_rate,
        set_fn=lambda d, _s, v: d.async_set_fade_rate(v),
    ),
    DreamScreenNumberDescription(
        key="minimum_luminosity",
        translation_key="minimum_luminosity",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda s: (
            None if s.minimum_luminosity is None else max(s.minimum_luminosity)
        ),
        set_fn=lambda d, _s, v: d.async_set_minimum_luminosity(v),
    ),
    *(
        DreamScreenNumberDescription(
            key=f"saturation_{color}",
            translation_key=f"saturation_{color}",
            native_min_value=0,
            native_max_value=255,
            native_step=1,
            entity_registry_enabled_default=False,
            value_fn=_channel(index),
            set_fn=_set_channel(index),
        )
        for index, color in enumerate(("red", "green", "blue"))
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up numbers for the values the device reports."""
    coordinator = entry.runtime_data
    async_add_entities(
        DreamScreenNumber(coordinator, description)
        for description in NUMBERS
        if description.value_fn(coordinator.data) is not None
    )


class DreamScreenNumber(DreamScreenEntity, NumberEntity):
    """A tuning value."""

    entity_description: DreamScreenNumberDescription
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        coordinator: DreamScreenCoordinator,
        description: DreamScreenNumberDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | None:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @dreamscreen_command
    async def async_set_native_value(self, value: float) -> None:
        """Set the value."""
        await self.entity_description.set_fn(
            self.coordinator.device, self.coordinator.data, round(value)
        )
