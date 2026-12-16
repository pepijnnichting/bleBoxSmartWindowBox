"""Tests for the BleBox config and reconfigure flows."""
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant

from custom_components.blebox_smartwindowbox.config_flow import (
    BleBoxSmartWindowBoxConfigFlow,
    _validate,
)
from custom_components.blebox_smartwindowbox.api import BleBoxApiError

DOMAIN = "blebox_smartwindowbox"


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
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
                with (
                    patch(
                        "custom_components.blebox_smartwindowbox.config_flow._validate",
                        new=AsyncMock(
                            return_value={
                                "title": "Window",
                                "unique_id": "test-device",
                            }
                        ),
                    ),
                    patch(
                        "custom_components.blebox_smartwindowbox.async_setup_entry",
                        new=AsyncMock(return_value=True),
                    ),
                    patch(
                        "custom_components.blebox_smartwindowbox.async_unload_entry",
                        new=AsyncMock(return_value=True),
                    ),
                ):
                    result = await hass.config_entries.flow.async_init(
                        DOMAIN,
                        context={"source": "user"},
                        data={"host": "127.0.0.1", "name": "Bedroom"},
                    )
                self.assertEqual(result["type"], "create_entry")
                self.assertEqual(result["title"], "Bedroom")
                self.assertEqual(result["data"]["host"], "127.0.0.1")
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

    async def test_reconfigure_success_updates_and_reloads_entry(self):
        flow = BleBoxSmartWindowBoxConfigFlow()
        flow.hass = SimpleNamespace()
        entry = SimpleNamespace(
            unique_id="original-device",
            data={"host": "192.168.1.10", "name": "Window"},
        )
        expected = {"type": "abort", "reason": "reconfigure_successful"}
        with (
            patch.object(flow, "_get_reconfigure_entry", return_value=entry),
            patch(
                "custom_components.blebox_smartwindowbox.config_flow._validate",
                new=AsyncMock(
                    return_value={"title": "Window", "unique_id": "original-device"}
                ),
            ),
            patch.object(
                flow,
                "async_update_reload_and_abort",
                return_value=expected,
            ),
        ):
            result = await flow.async_step_reconfigure(
                {"host": "192.168.1.11", "name": "Bedroom"}
            )
        self.assertEqual(result, expected)

    async def test_reconfigure_shows_current_data_as_defaults(self):
        flow = BleBoxSmartWindowBoxConfigFlow()
        entry = SimpleNamespace(
            unique_id="original-device",
            data={"host": "192.168.1.10", "name": "Window"},
        )
        with patch.object(flow, "_get_reconfigure_entry", return_value=entry):
            result = await flow.async_step_reconfigure()
        self.assertEqual(result["step_id"], "reconfigure")
