"""Background discovery of DreamScreen devices."""

from __future__ import annotations

from aiodreamscreen import (
    DiscoveredDevice,
    DreamScreenDevice,
    DreamScreenError,
    async_discover,
)

from homeassistant.components import network
from homeassistant.config_entries import SOURCE_INTEGRATION_DISCOVERY
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import discovery_flow

from .const import (
    CONF_MODEL,
    CONF_NAME,
    CONF_SERIAL,
    DISCOVERY_TIMEOUT,
    DOMAIN,
    LOGGER,
    REQUEST_TIMEOUT,
)
from .transport import async_get_transport


async def async_discover_devices(hass: HomeAssistant) -> list[DiscoveredDevice]:
    """Broadcast on every interface Home Assistant uses."""
    try:
        transport = await async_get_transport(hass)
    except DreamScreenError as err:
        LOGGER.debug("Discovery not possible: %s", err)
        return []
    addresses = {str(a) for a in await network.async_get_ipv4_broadcast_addresses(hass)}
    return await async_discover(
        transport, broadcast_addresses=sorted(addresses), timeout=DISCOVERY_TIMEOUT
    )


async def async_read_serial(hass: HomeAssistant, host: str) -> str | None:
    """Read the serial number of a device, None if it does not answer."""
    transport = await async_get_transport(hass)
    device = DreamScreenDevice(host, transport, timeout=REQUEST_TIMEOUT, retries=1)
    return await device.async_get_serial_number()


@callback
def async_trigger_discovery(
    hass: HomeAssistant, found: DiscoveredDevice, serial: str | None
) -> None:
    """Start a discovery flow for a found device."""
    discovery_flow.async_create_flow(
        hass,
        DOMAIN,
        context={"source": SOURCE_INTEGRATION_DISCOVERY},
        data={
            CONF_HOST: found.host,
            CONF_SERIAL: serial,
            CONF_NAME: found.state.name,
            CONF_MODEL: found.state.product_name,
        },
    )


async def async_run_discovery(hass: HomeAssistant) -> None:
    """Discover devices and offer them for setup."""
    for found in await async_discover_devices(hass):
        try:
            serial = await async_read_serial(hass, found.host)
        except DreamScreenError:
            serial = None
        async_trigger_discovery(hass, found, serial)
