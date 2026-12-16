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

    async def test_service_dispatches_set_position_data(self):
        entity = SimpleNamespace(
            entity_id="cover.window",
            available=True,
            async_set_cover_position=AsyncMock(),
        )
        component = SimpleNamespace(entities={"cover.window": entity})
        hass = SimpleNamespace(data={"cover": component})
        call = SimpleNamespace(
            data={"entity_id": "cover.window", "position": 50},
            context=SimpleNamespace(),
        )
        with patch(
            "custom_components.blebox_smartwindowbox.services.service.async_extract_entities",
            new=AsyncMock(return_value=[entity]),
        ):
            await _async_call_cover_entities(
                hass,
                call,
                "async_set_cover_position",
                position=50,
            )
        entity.async_set_cover_position.assert_awaited_once_with(position=50)

    async def test_global_service_callbacks_are_registered(self):
        hass = SimpleNamespace(
            services=SimpleNamespace(async_register=Mock())
        )
        async_setup_services(hass)
        for call in hass.services.async_register.call_args_list:
            name = call.args[1]
            callback = call.args[2]
            self.assertIn(name, {"favorite", "next_step", "set_position"})
            self.assertTrue(callable(callback))
        with patch(
            "custom_components.blebox_smartwindowbox.services._async_call_cover_entities",
            new=AsyncMock(),
        ) as dispatch:
            calls = hass.services.async_register.call_args_list
            await calls[0].args[2](SimpleNamespace(data={"entity_id": "cover.window"}))
            await calls[1].args[2](SimpleNamespace(data={"entity_id": "cover.window"}))
            await calls[2].args[2](SimpleNamespace(
                data={"entity_id": "cover.window", "position": 50}
            ))
        self.assertEqual(dispatch.await_count, 3)
