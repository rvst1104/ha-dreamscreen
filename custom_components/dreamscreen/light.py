"""Light platform: the DreamScreen backlight itself."""

from __future__ import annotations

from typing import Any

from aiodreamscreen import AmbientModeType, AmbientScene, Mode

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .entity import DreamScreenEntity, dreamscreen_command

PARALLEL_UPDATES = 1

EFFECT_VIDEO = "video"
EFFECT_MUSIC = "music"
SCENE_EFFECTS: dict[str, AmbientScene] = {
    scene.name.lower(): scene for scene in AmbientScene
}
MODE_EFFECTS: dict[str, Mode] = {EFFECT_VIDEO: Mode.VIDEO, EFFECT_MUSIC: Mode.MUSIC}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the light."""
    async_add_entities([DreamScreenLight(entry.runtime_data)])


def _to_percent(brightness: int) -> int:
    return max(1, round(brightness * 100 / 255))


class DreamScreenLight(DreamScreenEntity, LightEntity):
    """The LEDs, with video, music and ambient modes as effects."""

    _attr_name = None
    _attr_translation_key = "backlight"
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = [*MODE_EFFECTS, *SCENE_EFFECTS]

    def __init__(self, coordinator: DreamScreenCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "light")
        self._last_mode = Mode.VIDEO
        self._remember_mode()

    def _remember_mode(self) -> None:
        mode = self.coordinator.data.mode
        if mode in (Mode.VIDEO, Mode.MUSIC, Mode.AMBIENT):
            self._last_mode = Mode(mode)

    @callback
    def _handle_coordinator_update(self) -> None:
        self._remember_mode()
        super()._handle_coordinator_update()

    @property
    def is_on(self) -> bool:
        """Return True unless the device sleeps."""
        return self.coordinator.data.is_on

    @property
    def brightness(self) -> int:
        """Return brightness 0-255."""
        return round(self.coordinator.data.brightness * 255 / 100)

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        """Return the color only while ambient mode shows a solid color.

        In video and music mode the LEDs follow the picture or the audio, so
        reporting the stored ambient color would make the light look lit in
        that color when it may be dark.
        """
        state = self.coordinator.data
        if (
            state.mode == Mode.AMBIENT
            and state.ambient_mode_type != AmbientModeType.SCENE
        ):
            return state.ambient_color
        return None

    @property
    def effect(self) -> str | None:
        """Return the active mode or ambient scene."""
        state = self.coordinator.data
        for name, mode in MODE_EFFECTS.items():
            if state.mode == mode:
                return name
        if (
            state.mode == Mode.AMBIENT
            and state.ambient_mode_type == AmbientModeType.SCENE
            and state.ambient_scene is not None
        ):
            for name, scene in SCENE_EFFECTS.items():
                if scene == state.ambient_scene:
                    return name
        return None

    @dreamscreen_command
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, optionally with brightness, color or effect."""
        device = self.coordinator.device
        if (effect := kwargs.get(ATTR_EFFECT)) is not None:
            if effect in MODE_EFFECTS:
                await device.async_set_mode(MODE_EFFECTS[effect])
            else:
                await device.async_set_ambient_scene(SCENE_EFFECTS[effect])
        elif ATTR_RGB_COLOR in kwargs:
            await device.async_set_ambient_color(kwargs[ATTR_RGB_COLOR])
        elif not self.is_on:
            await device.async_set_mode(self._last_mode)
        if ATTR_BRIGHTNESS in kwargs:
            await device.async_set_brightness(_to_percent(kwargs[ATTR_BRIGHTNESS]))

    @dreamscreen_command
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Put the device to sleep."""
        await self.coordinator.device.async_set_mode(Mode.SLEEP)
