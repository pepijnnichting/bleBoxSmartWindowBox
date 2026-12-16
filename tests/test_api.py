"""Exercise HTTP responses and transport failure handling."""
import unittest
import json
import aiohttp
from types import SimpleNamespace
from unittest.mock import Mock

from custom_components.blebox_smartwindowbox.api import BleBoxApiError, BleBoxSmartWindowBoxApi


class FakeResponse:
    def __init__(self, status=200, payload=None, text=None):
        self.status = status
        self.payload = payload
        self.text = text

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def json(self, content_type=None):
        if self.text is not None:
            return json.loads(self.text)
        return self.payload


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.status = 200
        self.payload = {'window': {'motors': []}}
        self.text = '{"window": {"motors": []}}'
        self.session = SimpleNamespace(get=Mock(side_effect=self._get))
        self.api = BleBoxSmartWindowBoxApi(self.session, 'blebox.local')

    def _get(self, url, timeout):
        return FakeResponse(self.status, self.payload, self.text)

    async def asyncTearDown(self):
        pass

    async def test_valid_json_without_content_type(self):
        self.assertEqual(await self.api.window_extended_state(), {'window': {'motors': []}})

    async def test_host_accepts_http_scheme_and_trailing_slash(self):
        api = BleBoxSmartWindowBoxApi(self.session, 'http://127.0.0.1/')
        self.assertEqual(api.base_url, 'http://127.0.0.1')

    async def test_invalid_json_is_api_error(self):
        self.text = 'not JSON'
        self.payload = None
        with self.assertRaises(BleBoxApiError):
            await self.api.window_extended_state()

    async def test_non_object_json_is_api_error(self):
        self.payload = []
        self.text = None
        with self.assertRaisesRegex(BleBoxApiError, 'expected a JSON object'):
            await self.api.window_extended_state()

    async def test_http_error_is_api_error(self):
        self.status = 503
        with self.assertRaisesRegex(BleBoxApiError, 'HTTP 503'):
            await self.api.window_extended_state()

    async def test_disconnection_is_api_error(self):
        def disconnected(url, timeout):
            raise aiohttp.ClientConnectionError('offline')
        self.session.get.side_effect = disconnected
        with self.assertRaises(BleBoxApiError):
            await self.api.window_extended_state()

    async def test_send_motor_command(self):
        self.payload = {'response': 'ok'}
        self.text = None
        self.assertEqual(
            await self.api.send_motor_command(0, 'u'),
            {'response': 'ok'},
        )

    async def test_device_state_parses_metadata(self):
        self.payload = {'device': {
            'deviceName': 'Window',
            'type': 'smartWindowBox',
            'apiLevel': '20180604',
            'hv': '1.0',
            'fv': '2.0',
            'id': 'test-device',
            'ip': '192.168.1.10',
        }}
        self.text = None
        info = await self.api.device_state()
        self.assertEqual(info.device_id, 'test-device')
        self.assertEqual(info.ip, '192.168.1.10')
