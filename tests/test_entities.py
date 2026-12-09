"""Entity tests: snapshots of every platform plus all actions."""

from __future__ import annotations

from typing import Any

from aiodreamscreen import Command
from aiodreamscreen.const import RESET_PIC_KEY
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
)
from homeassistant.components.number import ATTR_VALUE, SERVICE_SET_VALUE
from homeassistant.components.select import ATTR_OPTION, SERVICE_SELECT_OPTION
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .fake import FakeTransport, make_4k_payload

LIGHT = "light.wohnzimmer"


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    "platforms",
    [
        [Platform.LIGHT],
        [Platform.SELECT],
        [Platform.SWITCH],
        [Platform.NUMBER],
        [Platform.BINARY_SENSOR],
        [Platform.BUTTON],
    ],
)
async def test_snapshots(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    await snapshot_platform(hass, entity_registry, snapshot, init_integration.entry_id)


async def _call(
    hass: HomeAssistant, domain: str, service: str, entity_id: str, **data: Any
) -> None:
    await hass.services.async_call(
        domain, service, {ATTR_ENTITY_ID: entity_id, **data}, blocking=True
    )


@pytest.mark.usefixtures("init_integration")
async def test_light_actions(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    await _call(hass, "light", SERVICE_TURN_OFF, LIGHT)
    assert hass.states.get(LIGHT).state == STATE_OFF

    # Turning on without arguments restores the last mode (video).
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT)
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT, **{ATTR_BRIGHTNESS: 128})
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT, **{ATTR_EFFECT: "music"})
    assert hass.states.get(LIGHT).attributes[ATTR_RGB_COLOR] is None  # music
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT, **{ATTR_EFFECT: "ocean"})
    state = hass.states.get(LIGHT)
    assert state.attributes[ATTR_EFFECT] == "ocean"
    assert state.attributes[ATTR_RGB_COLOR] is None
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT, **{ATTR_RGB_COLOR: (1, 2, 3)})
    state = hass.states.get(LIGHT)
    assert state.attributes[ATTR_EFFECT] is None
    assert state.attributes[ATTR_RGB_COLOR] == (1, 2, 3)

    assert fake_transport.writes() == [
        (Command.MODE, b"\x00"),
        (Command.MODE, b"\x01"),
        (Command.BRIGHTNESS, b"\x32"),
        (Command.MODE, b"\x02"),
        (Command.AMBIENT_MODE_TYPE, b"\x01"),
        (Command.AMBIENT_SCENE, b"\x03"),
        (Command.MODE, b"\x03"),
        (Command.AMBIENT_MODE_TYPE, b"\x00"),
        (Command.AMBIENT_COLOR, b"\x01\x02\x03"),
        (Command.MODE, b"\x03"),
    ]


async def test_light_turn_on_restores_ambient(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_transport: FakeTransport,
) -> None:
    fake_transport.payload = make_4k_payload(mode=3)
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    await _call(hass, "light", SERVICE_TURN_OFF, LIGHT)
    await _call(hass, "light", SERVICE_TURN_ON, LIGHT)
    assert fake_transport.writes()[-1] == (Command.MODE, b"\x03")


@pytest.mark.usefixtures("init_integration")
async def test_light_command_error(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    fake_transport.closed = True

    def _fail(_data: bytes, _host: str) -> None:
        from aiodreamscreen import DreamScreenConnectionError

        raise DreamScreenConnectionError("closed")

    fake_transport.send = _fail  # type: ignore[method-assign]
    with pytest.raises(HomeAssistantError, match="command failed"):
        await _call(hass, "light", SERVICE_TURN_OFF, LIGHT)


@pytest.mark.usefixtures("init_integration")
async def test_selects(hass: HomeAssistant, fake_transport: FakeTransport) -> None:
    assert hass.states.get("select.wohnzimmer_mode").state == "video"
    assert hass.states.get("select.wohnzimmer_hdmi_input").state == "Apple TV"
    assert hass.states.get("select.wohnzimmer_ambient_scene").state == "july_4th"
    assert hass.states.get("select.wohnzimmer_music_visualizer").state == "visualizer_2"
    assert hass.states.get("select.wohnzimmer_music_source").state == "hdmi"
    assert hass.states.get("select.wohnzimmer_color_boost").state == "medium"

    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_mode",
        **{ATTR_OPTION: "ambient"},
    )
    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_hdmi_input",
        **{ATTR_OPTION: "VU+"},
    )
    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_ambient_scene",
        **{ATTR_OPTION: "fireside"},
    )
    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_music_source",
        **{ATTR_OPTION: "audio_jack"},
    )
    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_music_visualizer",
        **{ATTR_OPTION: "visualizer_4"},
    )
    await _call(
        hass,
        "select",
        SERVICE_SELECT_OPTION,
        "select.wohnzimmer_color_boost",
        **{ATTR_OPTION: "high"},
    )
    assert fake_transport.writes() == [
        (Command.MODE, b"\x03"),
        (Command.HDMI_INPUT, b"\x01"),
        (Command.AMBIENT_MODE_TYPE, b"\x01"),
        (Command.AMBIENT_SCENE, b"\x01"),
        (Command.MODE, b"\x03"),
        (Command.MUSIC_MODE_SOURCE, b"\x01"),
        (Command.MUSIC_MODE_TYPE, b"\x03"),
        (Command.COLOR_BOOST, b"\x03"),
    ]
    assert hass.states.get("select.wohnzimmer_hdmi_input").state == "VU+"


@pytest.mark.usefixtures("init_integration")
async def test_select_invalid_device_value(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    fake_transport.push_write(Command.MODE, b"\x09")
    fake_transport.push_write(Command.HDMI_INPUT, b"\x07")
    await hass.async_block_till_done()
    assert hass.states.get("select.wohnzimmer_mode").state == "unknown"
    assert hass.states.get("select.wohnzimmer_hdmi_input").state == "unknown"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_switches(hass: HomeAssistant, fake_transport: FakeTransport) -> None:
    entity_id = "switch.wohnzimmer_hdr_tone_remapping"
    assert hass.states.get(entity_id).state == "on"
    await _call(hass, "switch", SERVICE_TURN_OFF, entity_id)
    assert hass.states.get(entity_id).state == "off"
    await _call(hass, "switch", SERVICE_TURN_ON, entity_id)
    assert fake_transport.writes() == [
        (Command.HDR_TONE_REMAPPING, b"\x00"),
        (Command.HDR_TONE_REMAPPING, b"\x01"),
    ]


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_numbers(hass: HomeAssistant, fake_transport: FakeTransport) -> None:
    for entity_id, value in (
        ("number.wohnzimmer_video_frame_delay", 10),
        ("number.wohnzimmer_fade_rate", 30),
        ("number.wohnzimmer_minimum_luminosity", 7),
        ("number.wohnzimmer_saturation_green", 128),
    ):
        await _call(hass, "number", SERVICE_SET_VALUE, entity_id, **{ATTR_VALUE: value})
    assert fake_transport.writes() == [
        (Command.VIDEO_FRAME_DELAY, b"\x0a"),
        (Command.FADE_RATE, b"\x1e"),
        (Command.MINIMUM_LUMINOSITY, b"\x07\x07\x07"),
        (Command.SATURATION, b"\xff\x80\xff"),
    ]
    assert hass.states.get("number.wohnzimmer_saturation_green").state == "128"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_number_invalid_value(hass: HomeAssistant) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number",
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: "number.wohnzimmer_video_frame_delay", ATTR_VALUE: 500},
            blocking=True,
        )


@pytest.mark.usefixtures("init_integration")
async def test_binary_sensors(hass: HomeAssistant) -> None:
    assert hass.states.get("binary_sensor.wohnzimmer_hdmi_1_signal").state == "on"
    assert hass.states.get("binary_sensor.wohnzimmer_hdmi_2_signal").state == "on"
    assert hass.states.get("binary_sensor.wohnzimmer_hdmi_3_signal").state == "off"


@pytest.mark.usefixtures("init_integration")
async def test_restart_button(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    await _call(hass, "button", SERVICE_PRESS, "button.wohnzimmer_restart")
    assert fake_transport.writes() == [(Command.RESET_PIC, RESET_PIC_KEY)]
