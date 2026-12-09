"""Owner of the one UDP socket DreamScreen traffic needs."""

from __future__ import annotations

import asyncio

from aiodreamscreen import DreamScreenTransport

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback

from .const import DATA_TRANSPORT


class TransportManager:
    """Create the shared transport on first use, close it when HA stops."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize."""
        self._hass = hass
        self._transport: DreamScreenTransport | None = None
        self._lock = asyncio.Lock()
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._async_stop)

    async def async_get(self) -> DreamScreenTransport:
        """Return the transport, binding UDP port 8888 if needed."""
        async with self._lock:
            if self._transport is None or self._transport.is_closed:
                self._transport = await DreamScreenTransport.create()
            return self._transport

    @callback
    def async_close(self) -> None:
        """Close the socket."""
        if self._transport is not None:
            self._transport.close()
            self._transport = None

    @callback
    def _async_stop(self, _event: Event) -> None:
        self.async_close()


async def async_get_transport(hass: HomeAssistant) -> DreamScreenTransport:
    """Return the shared transport."""
    if DATA_TRANSPORT not in hass.data:
        hass.data[DATA_TRANSPORT] = TransportManager(hass)
    return await hass.data[DATA_TRANSPORT].async_get()
