"""Tests for the BleBox config and reconfigure flows."""
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohttp import web
from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant

from custom_components.blebox_smartwindowbox.config_flow import (
    BleBoxSmartWindowBoxConfigFlow,
    _validate,
)
from custom_components.blebox_smartwindowbox.api import BleBoxApiError

DOMAIN = "blebox_smartwindowbox"


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        async def device(request):
            return web.json_response({"device": {
                "deviceName": "Window",
                "type": "smartWindowBox",
                "apiLevel": "20180604",
                "id": "test-device",
                "hv": "1.0",
                "fv": "2.0",
            }})

        app = web.Application()
        app.router.add_get("/api/device/state", device)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        self.port = site._server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        await self.runner.cleanup()

    async def test_user_flow_validates_before_creating_entry(self):
        from homeassistant.helpers import frame
        with tempfile.TemporaryDirectory() as config:
            components = __import__("pathlib").Path(config) / "custom_components"
            components.mkdir()
            source = __import__("pathlib").Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN
            (components / DOMAIN).symlink_to(source)
            hass = HomeAssistant(config)
            loader.async_setup(hass)
            frame.async_setup(hass)
            try:
                await bootstrap.async_from_config_dict({"homeassistant": {}}, hass)
                await hass.async_start()
                result = await hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": "user"},
                    data={"host": f"127.0.0.1:{self.port}", "name": "Bedroom"},
                )
                self.assertEqual(result["type"], "create_entry")
                self.assertEqual(result["title"], "Bedroom")
                self.assertEqual(result["data"]["host"], f"127.0.0.1:{self.port}")
            finally:
                await hass.async_stop()

    async def test_validate_rejects_missing_device_id(self):
        with patch(
            "custom_components.blebox_smartwindowbox.config_flow.async_get_clientsession"
        ), patch(
            "custom_components.blebox_smartwindowbox.config_flow.BleBoxSmartWindowBoxApi"
        ) as api_class:
            api_class.return_value.device_state = AsyncMock(
                return_value=SimpleNamespace(device_name="", device_id="")
            )
            with self.assertRaises(BleBoxApiError):
                await _validate(SimpleNamespace(), "blebox.local")

    async def test_user_flow_reports_connection_and_unknown_errors(self):
        flow = BleBoxSmartWindowBoxConfigFlow()
        flow.hass = SimpleNamespace()

        with patch(
            "custom_components.blebox_smartwindowbox.config_flow._validate",
            new=AsyncMock(side_effect=BleBoxApiError("offline")),
        ):
            result = await flow.async_step_user({"host": "offline.local", "name": ""})
        self.assertEqual(result["errors"]["base"], "cannot_connect")

        with patch(
            "custom_components.blebox_smartwindowbox.config_flow._validate",
            new=AsyncMock(side_effect=RuntimeError("unexpected")),
        ):
            result = await flow.async_step_user({"host": "broken.local", "name": ""})
        self.assertEqual(result["errors"]["base"], "unknown")

    async def test_reconfigure_rejects_wrong_device(self):
        flow = BleBoxSmartWindowBoxConfigFlow()
        flow.hass = SimpleNamespace()
        entry = SimpleNamespace(
            unique_id="original-device",
            data={"host": "192.168.1.10", "name": "Window"},
        )
        with patch.object(
            flow,
            "_get_reconfigure_entry",
            return_value=entry,
        ), patch(
            "custom_components.blebox_smartwindowbox.config_flow._validate",
            new=AsyncMock(
                return_value={"title": "Other", "unique_id": "different-device"}
            ),
        ):
            result = await flow.async_step_reconfigure(
                {"host": "192.168.1.11", "name": "Window"}
            )
        self.assertEqual(result["errors"]["base"], "wrong_device")
