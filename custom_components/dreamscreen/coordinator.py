"""Data update coordinator for DreamScreen."""

from __future__ import annotations

from aiodreamscreen import DreamScreenDevice, DreamScreenError, DreamScreenState

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, LOGGER, UPDATE_INTERVAL

type DreamScreenConfigEntry = ConfigEntry[DreamScreenCoordinator]


class DreamScreenCoordinator(DataUpdateCoordinator[DreamScreenState]):
    """Polls the device and applies the updates it pushes."""

    config_entry: DreamScreenConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DreamScreenConfigEntry,
        device: DreamScreenDevice,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_HOST]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.device = device
        self._polling = False
        self._unsub_push: CALLBACK_TYPE | None = None

    async def _async_setup(self) -> None:
        """Start listening for packets the device sends on its own."""
        self._unsub_push = self.device.register_callback(self._async_handle_push)

    async def _async_update_data(self) -> DreamScreenState:
        """Read the full state."""
        self._polling = True
        try:
            return await self.device.async_update()
        except DreamScreenError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"host": self.device.host},
            ) from err
        finally:
            self._polling = False

    @callback
    def _async_handle_push(self, state: DreamScreenState) -> None:
        """Publish state changes from writes and pushed packets."""
        if not self._polling:
            self.async_set_updated_data(state)

    @callback
    def async_shutdown_device(self) -> None:
        """Stop listening."""
        if self._unsub_push is not None:
            self._unsub_push()
            self._unsub_push = None
        self.device.stop()
