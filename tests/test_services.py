"""Tests for globally registered BleBox actions."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from custom_components.blebox_smartwindowbox.services import _async_call_cover_entities

from custom_components.blebox_smartwindowbox.services import async_setup_services


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_services_are_registered_globally(self):
        hass = SimpleNamespace(
            services=SimpleNamespace(async_register=Mock())
        )
        async_setup_services(hass)
        names = [call.args[1] for call in hass.services.async_register.call_args_list]
        self.assertEqual(names, ["favorite", "next_step", "set_position"])

    async def test_service_dispatches_to_target_cover(self):
        entity = SimpleNamespace(
            entity_id="cover.window",
            available=True,
            async_favorite=AsyncMock(),
        )
        component = SimpleNamespace(entities={"cover.window": entity})
        hass = SimpleNamespace(data={"cover": component})
        call = SimpleNamespace(
            data={"entity_id": "cover.window"},
            context=SimpleNamespace(),
        )
        with patch(
            "custom_components.blebox_smartwindowbox.services.service.async_extract_entities",
            new=AsyncMock(return_value=[entity]),
        ):
            await _async_call_cover_entities(hass, call, "async_favorite")
        entity.async_favorite.assert_awaited_once_with()

    async def test_service_dispatch_without_cover_component_is_safe(self):
        hass = SimpleNamespace(data={})
        call = SimpleNamespace(data={}, context=SimpleNamespace())
        await _async_call_cover_entities(hass, call, "async_favorite")
