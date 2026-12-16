"""Tests for redacted diagnostics."""
import unittest
from types import SimpleNamespace

from custom_components.blebox_smartwindowbox.diagnostics import (
    async_get_config_entry_diagnostics,
)


class DiagnosticsTests(unittest.IsolatedAsyncioTestCase):
    async def test_host_is_redacted(self):
        entry = SimpleNamespace(
            data={"host": "192.168.1.123", "name": "Window"},
            runtime_data=SimpleNamespace(
                coordinator=SimpleNamespace(
                    last_update_success=True,
                    data={"window": {"motors": []}},
                    device_info={"name": "Window"},
                )
            ),
        )
        result = await async_get_config_entry_diagnostics(None, entry)
        self.assertEqual(result["config"]["host"], "**REDACTED**")
