"""Config flow for DreamScreen."""

from __future__ import annotations

from typing import Any

from aiodreamscreen import (
    DiscoveredDevice,
    DreamScreenDevice,
    DreamScreenError,
    DreamScreenState,
)
import probatio as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.typing import DiscoveryInfoType

from .const import (
    CONF_MODEL,
    CONF_NAME,
    CONF_SERIAL,
    DOMAIN,
    LOGGER,
    REQUEST_TIMEOUT,
)
from .discovery import async_discover_devices
from .transport import async_get_transport

CONF_DEVICE = "device"


class DreamScreenConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a DreamScreen found by discovery or entered by hand."""

    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._discovered: dict[str, DiscoveredDevice] = {}
        self._discovery_info: DiscoveryInfoType = {}

    # -- helpers -------------------------------------------------------

    async def _async_probe(self, host: str) -> tuple[DreamScreenState, str | None]:
        """Read state and serial number; raise DreamScreenError if unreachable."""
        transport = await async_get_transport(self.hass)
        device = DreamScreenDevice(host, transport, timeout=REQUEST_TIMEOUT)
        state = await device.async_update()
        serial = await device.async_get_serial_number()
        return state, serial

    def _configured_hosts(self) -> set[str]:
        return {
            entry.data[CONF_HOST]
            for entry in self._async_current_entries(include_ignore=False)
        }

    async def _async_create(self, host: str) -> ConfigFlowResult:
        """Probe ``host`` and create the entry, or show manual step with error."""
        try:
            state, serial = await self._async_probe(host)
        except DreamScreenError as err:
            LOGGER.debug("Cannot reach %s: %s", host, err)
            return self._async_show_manual(host, {"base": "cannot_connect"})
        if serial:
            await self.async_set_unique_id(serial, raise_on_progress=False)
            self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._async_abort_entries_match({CONF_HOST: host})
        return self.async_create_entry(
            title=state.name or state.product_name, data={CONF_HOST: host}
        )

    def _async_show_manual(
        self, host: str = "", errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_form(
            step_id="manual",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}), {CONF_HOST: host}
            ),
            errors=errors or {},
        )

    # -- user ----------------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search the network; offer the devices found or manual entry."""
        configured = self._configured_hosts()
        self._discovered = {
            found.host: found
            for found in await async_discover_devices(self.hass)
            if found.host not in configured
        }
        if not self._discovered:
            return await self.async_step_manual()
        return self.async_show_menu(
            step_id="user", menu_options=["pick_device", "manual"]
        )

    async def async_step_pick_device(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick one of the discovered devices."""
        if user_input is not None:
            return await self._async_create(user_input[CONF_DEVICE])
        options = {
            host: f"{found.state.name or found.state.product_name} ({host})"
            for host, found in self._discovered.items()
        }
        return self.async_show_form(
            step_id="pick_device",
            data_schema=vol.Schema({vol.Required(CONF_DEVICE): vol.In(options)}),
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Enter the IP address or host name by hand."""
        if user_input is None:
            return self._async_show_manual()
        return await self._async_create(user_input[CONF_HOST].strip())

    # -- discovery -----------------------------------------------------

    async def async_step_integration_discovery(
        self, discovery_info: DiscoveryInfoType
    ) -> ConfigFlowResult:
        """Handle a device found by the background discovery."""
        host: str = discovery_info[CONF_HOST]
        if serial := discovery_info.get(CONF_SERIAL):
            await self.async_set_unique_id(serial)
            self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._async_abort_entries_match({CONF_HOST: host})
        self._discovery_info = discovery_info
        self.context["title_placeholders"] = {
            "name": discovery_info.get(CONF_NAME)
            or discovery_info.get(CONF_MODEL, host)
        }
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to confirm a discovered device."""
        if user_input is not None:
            return await self._async_create(self._discovery_info[CONF_HOST])
        self._set_confirm_only()
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={
                "name": str(self._discovery_info.get(CONF_NAME) or ""),
                "model": str(self._discovery_info.get(CONF_MODEL) or ""),
                "host": self._discovery_info[CONF_HOST],
            },
        )

    # -- reconfigure ---------------------------------------------------

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of an existing device."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                _, serial = await self._async_probe(host)
            except DreamScreenError:
                errors["base"] = "cannot_connect"
            else:
                if entry.unique_id is not None:
                    await self.async_set_unique_id(serial)
                    self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_HOST: host}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}),
                user_input or {CONF_HOST: entry.data[CONF_HOST]},
            ),
            errors=errors,
        )
