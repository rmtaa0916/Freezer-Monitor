import json
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
import alexa_source_probe as m


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 13, 3, 0, tzinfo=timezone.utc).timestamp()
        self.conf = {m.ENABLE: '1', 'FREEZER_ALEXA_PROBE_ENABLED': '1', m.HOSTS: 'still.example.invalid',
                     'FREEZER_ALEXA_PROBE_START_UTC': '2026-12-13T03:00:00Z',
                     'FREEZER_ALEXA_PROBE_END_UTC': '2026-12-13T03:15:00Z'}
        self.data = {'revision': 1, 'envelope': 'fixture', 'expected_device_id': '123'}
        self.probe = Mock(return_value={'status': 'RESPONSE_CLASSIFIED', 'stream': 'ABSENT',
            'snapshot': 'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED', 'expiration_seconds': 300})
        self.unseal = patch.object(m, 'unseal', return_value=json.dumps({'region': 'sg', 'obtained_at': int(self.now)-10, 'expires_in': 3600}))
        self.mock_unseal = self.unseal.start()
        self.addCleanup(self.unseal.stop)
        m._USED.clear()
        self.addCleanup(m._USED.clear)

    def call(self, config=None, data=None, now=None):
        return m.alexa_probe(self.data if data is None else data, b'fixture', self.conf if config is None else config,
                             now=self.now if now is None else now, probe=self.probe)

    def test_disabled_before_unseal(self):
        for conf in ({}, {**self.conf, m.ENABLE: '0'}, {**self.conf, m.HOSTS: ''}, {**self.conf, m.HOSTS: '*.example.invalid'}):
            self.assertEqual(self.call(config=conf)['status'], 'PROBE_DISABLED')
        self.mock_unseal.assert_not_called()
        self.probe.assert_not_called()

    def test_expired_window(self):
        self.assertEqual(self.call(now=self.now+900)['status'], 'PROBE_DISABLED')
        self.probe.assert_not_called()

    def test_once_and_flags(self):
        r = self.call()
        self.assertEqual(r['snapshot'], 'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED')
        for k in ('monitoring_enabled', 'fresh_frame_verified', 'usable_capture_verified'):
            self.assertIs(r[k], False)
        self.assertEqual(self.probe.call_args.args[2], ('still.example.invalid',))
        self.assertEqual(self.call()['status'], 'PROBE_ALREADY_ATTEMPTED')
        self.probe.assert_called_once()

    def test_bad_device(self):
        with self.assertRaisesRegex(ValueError, 'SESSION_OR_ID_REJECTED'):
            self.call(data={**self.data, 'expected_device_id': 'bad'})
        self.probe.assert_not_called()

    def test_capture_lock(self):
        m.CAPTURE_LOCK.acquire()
        try:
            self.assertEqual(self.call()['status'], 'CAPTURE_BUSY')
        finally:
            m.CAPTURE_LOCK.release()
        self.probe.assert_not_called()

    def test_uncertain_no_retry_no_leak(self):
        self.probe.side_effect = RuntimeError('private synthetic URL')
        self.assertEqual(self.call()['status'], 'PROBE_OUTCOME_UNCERTAIN')
        self.assertEqual(self.call()['status'], 'PROBE_ALREADY_ATTEMPTED')

    def test_untrusted_output(self):
        self.probe.return_value = {'status': 'RESPONSE_CLASSIFIED', 'snapshot': 'http://still.example.invalid/private'}
        r = self.call()
        self.assertEqual(r['status'], 'PROBE_OUTCOME_UNCERTAIN')
        self.assertNotIn('private', json.dumps(r))
