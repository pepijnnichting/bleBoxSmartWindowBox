from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import BleBoxConfigEntry
from .const import CONF_HOST

TO_REDACT = {CONF_HOST}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: BleBoxConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    coordinator = entry.runtime_data.coordinator
    data = {
        "config": dict(entry.data),
        "available": coordinator.last_update_success,
        "state": coordinator.data,
        "device_info": coordinator.device_info,
    }
    return async_redact_data(data, TO_REDACT)
