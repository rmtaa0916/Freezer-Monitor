"""In-process handler tests: no HTTP server, external network or real camera operations."""
import io
import json
import unittest
from email.message import Message
from types import SimpleNamespace
from unittest.mock import Mock, patch
import health_server as h
import alexa_source_probe as p


class RecoveryRouteTests(unittest.TestCase):
    def setUp(self):
        self.token = 'a'*64
        self.env = {'FREEZER_STAGING_API_TOKEN': self.token, 'FREEZER_STAGING_VAULT_KEY': 'b'*64,
                    p.ENABLE: '1'}
        self.probe = Mock(return_value={'status': 'PROBE_DISABLED', 'monitoring_enabled': False,
            'fresh_frame_verified': False, 'usable_capture_verified': False})

    def request(self, body=b'{}', token='valid', enabled=True, content_type='application/json', path=None):
        headers = Message()
        headers['Content-Type'] = content_type
        headers['Content-Length'] = str(len(body))
        if token is not None:
            headers['Authorization'] = 'Bearer ' + (self.token if token == 'valid' else token)
        obj = SimpleNamespace(path=path or h.ALEXA_PROBE, headers=headers, rfile=io.BytesIO(body), respond=Mock())
        with patch.dict('os.environ', {**self.env, p.ENABLE: '1' if enabled else '0'}, clear=True), patch.object(p, 'alexa_probe', self.probe):
            h.Handler.do_POST(obj)
        return obj.respond.call_args.args

    def test_disabled_route(self):
        self.assertEqual(self.request(enabled=False)[0], 404)
        self.probe.assert_not_called()

    def test_unauthorized(self):
        self.assertEqual(self.request(token=None)[0], 401)
        self.probe.assert_not_called()

    def test_invalid_content(self):
        for body, ctype in ((b'{}', 'text/plain'), (b'x'*12001, 'application/json'), (b'[]', 'application/json')):
            self.assertEqual(self.request(body=body, content_type=ctype)[0], 400)
        self.probe.assert_not_called()

    def test_authorized_mock_dispatch(self):
        code, result = self.request(body=json.dumps({'revision': 1}).encode())
        self.assertEqual(code, 200)
        self.assertFalse(result['usable_capture_verified'])
        self.assertEqual(self.probe.call_args.args[0], {'revision': 1})
        self.probe.assert_called_once()

    def test_safe_error_status(self):
        self.probe.side_effect = ValueError('private synthetic URL')
        self.assertEqual(self.request(), (400, {'status': 'ALEXA_PROBE_REJECTED'}))

    def test_unknown_route(self):
        self.assertEqual(self.request(path='/v1/camera/not-a-route')[0], 404)
        self.probe.assert_not_called()
