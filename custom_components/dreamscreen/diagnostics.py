"""Diagnostics for DreamScreen."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import DreamScreenConfigEntry

TO_REDACT = {CONF_HOST, "unique_id", "serial"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: DreamScreenConfigEntry,
) -> dict[str, Any]:
    """Return entry data and the full device state including the raw payload."""
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(
            {"data": dict(entry.data), "unique_id": entry.unique_id}, TO_REDACT
        ),
        "last_update_success": coordinator.last_update_success,
        "state": coordinator.data.as_dict(),
    }
