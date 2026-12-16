from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import service

from .const import DOMAIN

DATA_COMPONENT = "cover"

SET_POSITION_SCHEMA = {
    vol.Required("position"): vol.All(
        vol.Coerce(int),
        vol.Range(min=0, max=100),
    )
}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register integration actions."""
    async def favorite(call: ServiceCall) -> None:
        await _async_call_cover_entities(hass, call, "async_favorite")

    async def next_step(call: ServiceCall) -> None:
        await _async_call_cover_entities(hass, call, "async_next_step")

    async def set_position(call: ServiceCall) -> None:
        await _async_call_cover_entities(
            hass,
            call,
            "async_set_cover_position",
            position=call.data["position"],
        )

    hass.services.async_register(
        DOMAIN,
        "favorite",
        favorite,
        cv.make_entity_service_schema({}),
    )
    hass.services.async_register(
        DOMAIN,
        "next_step",
        next_step,
        cv.make_entity_service_schema({}),
    )
    hass.services.async_register(
        DOMAIN,
        "set_position",
        set_position,
        cv.make_entity_service_schema(SET_POSITION_SCHEMA),
    )


async def _async_call_cover_entities(
    hass: HomeAssistant,
    call: ServiceCall,
    method_name: str,
    **kwargs: object,
) -> None:
    component = hass.data.get(DATA_COMPONENT)
    if component is None:
        return
    entities = await service.async_extract_entities(component.entities, call)
    for entity in entities:
        method = getattr(entity, method_name)
        await method(**kwargs)
