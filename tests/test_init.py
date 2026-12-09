"""Setup, unload, polling, push and discovery tests."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from aiodreamscreen import Command, DreamScreenConnectionError
from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.dreamscreen.const import DOMAIN
from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY, ConfigEntryState
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STOP,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .fake import FakeTransport

LIGHT = "light.wohnzimmer"


async def test_setup_and_unload(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    fake_transport: FakeTransport,
) -> None:
    assert init_integration.state is ConfigEntryState.LOADED
    assert hass.states.get(LIGHT).state == STATE_ON
    assert fake_transport.listeners

    await hass.config_entries.async_unload(init_integration.entry_id)
    await hass.async_block_till_done()
    assert init_integration.state is ConfigEntryState.NOT_LOADED

    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert fake_transport.closed


async def test_setup_retry_when_offline(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_transport: FakeTransport,
) -> None:
    fake_transport.online = False
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retry_when_port_busy(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    mock_config_entry.add_to_hass(hass)
    with patch(
        "custom_components.dreamscreen.transport.DreamScreenTransport.create",
        new=AsyncMock(side_effect=DreamScreenConnectionError("in use")),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unavailable_and_recovery(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    fake_transport: FakeTransport,
    freezer: FrozenDateTimeFactory,
) -> None:
    fake_transport.online = False
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == STATE_UNAVAILABLE

    fake_transport.online = True
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == STATE_ON


async def test_push_update(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    fake_transport: FakeTransport,
) -> None:
    fake_transport.push_write(Command.MODE, b"\x00")
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == STATE_OFF


async def test_background_discovery_offers_new_device(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert len(flows) == 1
    assert flows[0]["context"]["source"] == SOURCE_INTEGRATION_DISCOVERY
    assert flows[0]["context"]["unique_id"] == "0A1B2C3D"
    assert any(host == "192.168.1.255" for _data, host in fake_transport.sent)


async def test_background_discovery_without_socket(hass: HomeAssistant) -> None:
    with patch(
        "custom_components.dreamscreen.transport.DreamScreenTransport.create",
        new=AsyncMock(side_effect=DreamScreenConnectionError("in use")),
    ):
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)


async def test_background_discovery_serial_error(
    hass: HomeAssistant, fake_transport: FakeTransport
) -> None:
    with patch(
        "custom_components.dreamscreen.discovery.async_read_serial",
        side_effect=DreamScreenConnectionError,
    ):
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flows[0]["context"].get("unique_id") is None
    assert flows[0]["context"]["title_placeholders"] == {"name": "Wohnzimmer"}
