"""Select platform: mode, HDMI input, ambient scene, music source."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from aiodreamscreen import (
    AmbientScene,
    ColorBoost,
    DreamScreenDevice,
    DreamScreenState,
    HdmiInput,
    Mode,
    MusicSource,
    MusicVisualizer,
)

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity, dreamscreen_command

PARALLEL_UPDATES = 1


def _options(
    enum: type[Mode | AmbientScene | MusicVisualizer | MusicSource | ColorBoost],
) -> list[str]:
    return [member.name.lower() for member in enum]


@dataclass(frozen=True, kw_only=True)
class DreamScreenSelectDescription(SelectEntityDescription):
    """Maps a select to a state field and a setter."""

    value_fn: Callable[[DreamScreenState], int | None]
    select_fn: Callable[[DreamScreenDevice, int], Awaitable[None]]


SELECTS: tuple[DreamScreenSelectDescription, ...] = (
    DreamScreenSelectDescription(
        key="mode",
        translation_key="mode",
        options=_options(Mode),
        value_fn=lambda s: s.mode,
        select_fn=lambda d, v: d.async_set_mode(Mode(v)),
    ),
    DreamScreenSelectDescription(
        key="ambient_scene",
        translation_key="ambient_scene",
        options=_options(AmbientScene),
        value_fn=lambda s: s.ambient_scene,
        select_fn=lambda d, v: d.async_set_ambient_scene(AmbientScene(v)),
    ),
    DreamScreenSelectDescription(
        key="music_visualizer",
        translation_key="music_visualizer",
        entity_category=EntityCategory.CONFIG,
        options=_options(MusicVisualizer),
        value_fn=lambda s: s.music_visualizer,
        select_fn=lambda d, v: d.async_set_music_visualizer(MusicVisualizer(v)),
    ),
    DreamScreenSelectDescription(
        key="music_source",
        translation_key="music_source",
        entity_category=EntityCategory.CONFIG,
        options=_options(MusicSource),
        value_fn=lambda s: s.music_source,
        select_fn=lambda d, v: d.async_set_music_source(MusicSource(v)),
    ),
    DreamScreenSelectDescription(
        key="color_boost",
        translation_key="color_boost",
        entity_category=EntityCategory.CONFIG,
        options=_options(ColorBoost),
        value_fn=lambda s: s.color_boost,
        select_fn=lambda d, v: d.async_set_color_boost(ColorBoost(v)),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up selects for the features the device reports."""
    coordinator = entry.runtime_data
    entities: list[SelectEntity] = [
        DreamScreenSelect(coordinator, description)
        for description in SELECTS
        if description.value_fn(coordinator.data) is not None
    ]
    if coordinator.data.hdmi_input is not None:
        entities.append(DreamScreenHdmiSelect(coordinator))
    async_add_entities(entities)


class DreamScreenSelect(DreamScreenEntity, SelectEntity):
    """A select backed by an enum of the protocol."""

    entity_description: DreamScreenSelectDescription

    def __init__(
        self,
        coordinator: DreamScreenCoordinator,
        description: DreamScreenSelectDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.entity_description.value_fn(self.coordinator.data)
        options = self.entity_description.options or []
        if value is None or not 0 <= value < len(options):
            return None
        return options[value]

    @dreamscreen_command
    async def async_select_option(self, option: str) -> None:
        """Apply the option."""
        options = self.entity_description.options or []
        await self.entity_description.select_fn(
            self.coordinator.device, options.index(option)
        )


class DreamScreenHdmiSelect(DreamScreenEntity, SelectEntity):
    """HDMI input, labelled with the names set in the DreamScreen app."""

    _attr_translation_key = "hdmi_input"

    def __init__(self, coordinator: DreamScreenCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "hdmi_input")

    @property
    def options(self) -> list[str]:
        """Return input names, made unique and never empty."""
        names = self.coordinator.data.hdmi_input_names or ("", "", "")
        result: list[str] = []
        for index, name in enumerate(names):
            label = name or f"HDMI {index + 1}"
            if label in result:
                label = f"{label} (HDMI {index + 1})"
            result.append(label)
        return result

    @property
    def current_option(self) -> str | None:
        """Return the selected input."""
        index = self.coordinator.data.hdmi_input
        if index is None or not 0 <= index < len(HdmiInput):
            return None
        return self.options[index]

    @dreamscreen_command
    async def async_select_option(self, option: str) -> None:
        """Switch the input."""
        await self.coordinator.device.async_set_hdmi_input(
            HdmiInput(self.options.index(option))
        )
