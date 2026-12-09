"""Base entity for DreamScreen."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, cast

from aiodreamscreen import DreamScreenError, DreamScreenUnsupportedError

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import DreamScreenCoordinator


def device_identifier(coordinator: DreamScreenCoordinator) -> str:
    """Return the id used for the device and as entity unique id prefix."""
    entry = coordinator.config_entry
    return entry.unique_id or entry.entry_id


class DreamScreenEntity(CoordinatorEntity[DreamScreenCoordinator]):
    """Common attributes of all DreamScreen entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DreamScreenCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator)
        identifier = device_identifier(coordinator)
        state = coordinator.data
        self._attr_unique_id = f"{identifier}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            manufacturer=MANUFACTURER,
            model=state.product_name,
            name=state.name or state.product_name,
            sw_version=state.firmware_version,
            hw_version=state.hardware_version,
            serial_number=coordinator.config_entry.unique_id,
        )


def dreamscreen_command[F: Callable[..., Coroutine[Any, Any, Any]]](func: F) -> F:
    """Translate library errors of an entity action into HA errors."""

    @wraps(func)
    async def _wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await func(*args, **kwargs)
        except (ValueError, DreamScreenUnsupportedError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_value",
                translation_placeholders={"error": str(err)},
            ) from err
        except DreamScreenError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    return cast("F", _wrapper)
