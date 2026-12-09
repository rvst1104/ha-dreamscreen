"""Constants for the DreamScreen integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import TYPE_CHECKING, Final

from homeassistant.util.hass_dict import HassKey

if TYPE_CHECKING:
    from .transport import TransportManager

DOMAIN: Final = "dreamscreen"
LOGGER = logging.getLogger(__package__)

CONF_SERIAL: Final = "serial"
CONF_NAME: Final = "name"
CONF_MODEL: Final = "model"

MANUFACTURER: Final = "DreamScreen"

# The device pushes changes; polling only catches anything missed.
UPDATE_INTERVAL: Final = timedelta(seconds=60)
DISCOVERY_INTERVAL: Final = timedelta(minutes=15)
DISCOVERY_TIMEOUT: Final = 2.0
REQUEST_TIMEOUT: Final = 2.0

DATA_TRANSPORT: HassKey[TransportManager] = HassKey(f"{DOMAIN}_transport")
