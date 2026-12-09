"""The DreamScreen integration."""

from __future__ import annotations

from datetime import datetime

from aiodreamscreen import DreamScreenDevice, DreamScreenError

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType

from .const import DISCOVERY_INTERVAL, DOMAIN, REQUEST_TIMEOUT
from .coordinator import DreamScreenConfigEntry, DreamScreenCoordinator
from .discovery import async_run_discovery
from .transport import async_get_transport

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Discover devices after start and every 15 minutes."""

    async def _discover(_now: datetime | HomeAssistant) -> None:
        await async_run_discovery(hass)

    async_at_started(hass, _discover)
    async_track_time_interval(
        hass, _discover, DISCOVERY_INTERVAL, cancel_on_shutdown=True
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DreamScreenConfigEntry) -> bool:
    """Set up a DreamScreen from a config entry."""
    try:
        transport = await async_get_transport(hass)
    except DreamScreenError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="port_in_use",
            translation_placeholders={"error": str(err)},
        ) from err
    device = DreamScreenDevice(
        entry.data[CONF_HOST], transport, timeout=REQUEST_TIMEOUT
    )
    coordinator = DreamScreenCoordinator(hass, entry, device)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_shutdown_device)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: DreamScreenConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
