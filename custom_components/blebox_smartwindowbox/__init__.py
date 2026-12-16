from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers import config_validation as cv

from .api import BleBoxSmartWindowBoxApi
from .const import DOMAIN, PLATFORMS
from .coordinator import BleBoxCoordinator
from .services import async_setup_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


@dataclass
class BleBoxRuntimeData:
    api: BleBoxSmartWindowBoxApi
    coordinator: BleBoxCoordinator


type BleBoxConfigEntry = ConfigEntry[BleBoxRuntimeData]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the BleBox integration."""
    async_setup_services(hass)
    return True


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


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    entry: BleBoxConfigEntry,
    device_entry: DeviceEntry,
) -> bool:
    """Allow removal of stale device registry entries."""
    return True