import unittest
from unittest.mock import Mock, patch
from stream_lease import StreamLease
from stream_lease_capture import capture_reusable_hls, provider_ttl, accepted_jpeg
import stream_lease_capture as adapter


class CaptureLeaseTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.lease = StreamLease(clock=lambda: self.now)
        self.did = '123'
        self.payload = {'fixture': 'session-one'}
        self.address = 'https://example.invalid/fixture.m3u8'
        self.jpeg = b'\xff\xd8fixture\xff\xd9'
        self.api = Mock()
        self.api.call_action.return_value = {
            'code': 0, 'did': self.did,
            'out': [self.address, 'fixture-receiver', 'fixture-token', 3600]}
        self.decoder = Mock(return_value=self.jpeg)
        self.inventory = Mock(return_value=(
            {self.did: {'model': adapter.TARGET_MODEL,
                        'name': adapter.TARGET_NAME, 'online': True}},
            {self.did}))
        session = Mock()
        session.__enter__ = Mock(return_value=session)
        session.__exit__ = Mock(return_value=False)
        def trusted(result):
            if result.get('code') != 0 or result['out'][0] != self.address:
                raise ValueError('NO_UNIQUE_HLS_ADDRESS')
            return self.address
        patches = {
            'AuthData': Mock(), 'CaptureSession': Mock(return_value=session),
            'CloudApi': Mock(return_value=self.api),
            'candidate_inventory': self.inventory, 'trusted_hls': trusted,
        }
        self.patcher = patch.multiple(adapter, **patches)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def capture(self):
        return capture_reusable_hls(self.payload, self.did,
                                    decoder=self.decoder, lease=self.lease)

    def test_reuse_at_five_minutes_still_checks_identity(self):
        self.assertEqual(self.capture(), self.jpeg)
        self.now = 300
        self.assertEqual(self.capture(), self.jpeg)
        self.assertEqual(self.api.call_action.call_count, 1)
        self.assertEqual(self.inventory.call_count, 2)
        self.assertEqual(self.decoder.call_count, 2)

    def test_renewed_session_requires_new_address(self):
        self.capture()
        self.payload = {'fixture': 'session-two'}
        self.capture()
        self.assertEqual(self.api.call_action.call_count, 2)

    def test_offline_camera_rejects_cached_address(self):
        self.capture()
        self.inventory.return_value[0][self.did]['online'] = False
        with self.assertRaisesRegex(ValueError, 'TARGET_OFFLINE'):
            self.capture()
        self.assertEqual(self.decoder.call_count, 1)
        self.inventory.return_value[0][self.did]['online'] = True
        self.capture()
        self.assertEqual(self.api.call_action.call_count, 2)

    def test_failed_decode_invalidates_without_retry(self):
        self.capture()
        self.decoder.side_effect = RuntimeError('fixture failure')
        with self.assertRaises(RuntimeError):
            self.capture()
        self.assertEqual(self.api.call_action.call_count, 1)
        self.decoder.side_effect = None
        self.capture()
        self.assertEqual(self.api.call_action.call_count, 2)

    def test_expiry_extraction(self):
        self.assertEqual(provider_ttl(self.api.call_action.return_value,
                                      self.address), 3600)
        self.assertIsNone(provider_ttl({'out':[self.address]}, self.address))

    def test_invalid_jpeg(self):
        self.assertFalse(accepted_jpeg(b'not a jpeg'))
        self.decoder.return_value = b'not a jpeg'
        with self.assertRaises(ValueError):
            self.capture()
        self.decoder.return_value = self.jpeg
        self.capture()
        self.assertEqual(self.api.call_action.call_count, 2)
