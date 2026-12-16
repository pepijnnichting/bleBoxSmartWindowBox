from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BleBoxSmartWindowBoxApi
from .const import PLATFORMS
from .coordinator import BleBoxCoordinator


@dataclass
class BleBoxRuntimeData:
    api: BleBoxSmartWindowBoxApi
    coordinator: BleBoxCoordinator


type BleBoxConfigEntry = ConfigEntry[BleBoxRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: BleBoxConfigEntry) -> bool:
    session = async_get_clientsession(hass)
    api = BleBoxSmartWindowBoxApi(session=session, host=entry.data["host"])

    coordinator = BleBoxCoordinator(hass, api, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = BleBoxRuntimeData(api=api, coordinator=coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BleBoxConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)