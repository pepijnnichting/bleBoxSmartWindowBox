from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BleBoxSmartWindowBoxApi, BleBoxApiError
from .const import DOMAIN, CONF_HOST, CONF_NAME, DEFAULT_NAME


async def _validate(hass: HomeAssistant, host: str) -> dict[str, str]:
    api = BleBoxSmartWindowBoxApi(async_get_clientsession(hass), host)
    info = await api.device_state()
    if not info.device_id:
        raise BleBoxApiError("No device id returned")
    return {
        "title": info.device_name or DEFAULT_NAME,
        "unique_id": info.device_id,
    }


class BleBoxSmartWindowBoxConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> Any:
        errors = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            name = user_input.get(CONF_NAME) or None

            try:
                result = await _validate(self.hass, host)
            except BleBoxApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(result["unique_id"])
                self._abort_if_unique_id_configured()

                data = {CONF_HOST: host}
                if name:
                    data[CONF_NAME] = name

                return self.async_create_entry(
                    title=name or result["title"],
                    data=data,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): vol.All(str, vol.Length(min=1)),
                vol.Optional(CONF_NAME, default=""): vol.All(str, vol.Length(max=100)),
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)  # type: ignore[arg-type]

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> Any:
        errors = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            host = user_input[CONF_HOST]
            name = user_input.get(CONF_NAME) or None

            try:
                result = await _validate(self.hass, host)
            except BleBoxApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                if result["unique_id"] != entry.unique_id:
                    errors["base"] = "wrong_device"
                else:
                    data = {CONF_HOST: host}
                    if name:
                        data[CONF_NAME] = name
                    else:
                        data.pop(CONF_NAME, None)
                    return self.async_update_reload_and_abort(
                        entry,
                        data_updates=data,
                    )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_HOST,
                    default=entry.data[CONF_HOST],
                ): vol.All(str, vol.Length(min=1)),
                vol.Optional(
                    CONF_NAME,
                    default=entry.data.get(CONF_NAME, ""),
                ): vol.All(str, vol.Length(max=100)),
            }
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,  # type: ignore[arg-type]
            errors=errors,
        )