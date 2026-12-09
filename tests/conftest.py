"""Fixtures for DreamScreen tests."""

from __future__ import annotations

from collections.abc import Generator
from ipaddress import IPv4Address
from unittest.mock import AsyncMock, PropertyMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.syrupy import HomeAssistantSnapshotExtension
from syrupy.assertion import SnapshotAssertion

from custom_components.dreamscreen.const import DOMAIN
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .fake import HOST, SERIAL, FakeTransport


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> Generator[None]:
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def fake_transport() -> Generator[FakeTransport]:
    """Replace the UDP socket with an in-process fake device."""
    transport = FakeTransport()
    with (
        patch(
            "custom_components.dreamscreen.transport.DreamScreenTransport.create",
            new=AsyncMock(return_value=transport),
        ),
        patch(
            "custom_components.dreamscreen.discovery.network.async_get_ipv4_broadcast_addresses",
            new=AsyncMock(return_value={IPv4Address("192.168.1.255")}),
        ),
        patch("custom_components.dreamscreen.discovery.DISCOVERY_TIMEOUT", 0),
    ):
        yield transport


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a configured DreamScreen entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Wohnzimmer",
        unique_id=SERIAL,
        data={CONF_HOST: HOST},
    )


@pytest.fixture
async def init_integration(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_transport: FakeTransport,
) -> MockConfigEntry:
    """Set up the integration with the fake device."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry


@pytest.fixture
def platforms() -> list[str]:
    """Platforms to load; overridden per test module."""
    return []


@pytest.fixture(autouse=True)
def _limit_platforms(platforms: list[str]) -> Generator[None]:
    if not platforms:
        yield
        return
    with patch("custom_components.dreamscreen.PLATFORMS", platforms):
        yield


@pytest.fixture
def entity_registry_enabled_by_default() -> Generator[None]:
    """Enable entities that are disabled by default."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock,
        return_value=True,
    ):
        yield


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Use Home Assistant's snapshot serializer (stable ids and timestamps)."""
    return snapshot.use_extension(HomeAssistantSnapshotExtension)
