import base64
import hashlib
import json
import math
import unittest
from unittest.mock import Mock,patch

from cloud_oauth_bootstrap import SESSION_SCOPE
from live_frame_check import CAPTURE_LOCK,extract_calibration_jpeg
from session_vault import seal
from source_quality_canary import source_canary_enabled,source_quality_sample


def jpeg(width=640,height=360):
    # Bounded SOF header fixture for metadata-only validation; no pixel decoder.
    return b'\xff\xd8\xff\xc0\x00\x0b\x08'+height.to_bytes(2,'big')+width.to_bytes(2,'big')+b'\x01\x01\x11\x00\xff\xd9'


class SourceQualityCanaryTests(unittest.TestCase):
    def setUp(self):
        self.now=1800000000
        self.config=dict(FREEZER_SOURCE_CANARY_ENABLED='1',
                         FREEZER_SOURCE_CANARY_START_UTC=str(self.now),
                         FREEZER_SOURCE_CANARY_END_UTC=str(self.now+120))
        self.key=b'k'*32
        payload=dict(region='sg',obtained_at=self.now-5,expires_in=3600)
        self.data=dict(revision=1,expected_device_id='123',
                       envelope=seal(json.dumps(payload).encode(),self.key,SESSION_SCOPE,1),
                       video_attribute=1,intent='compare-source-quality')

    def test_default_off_and_exact_window_boundaries(self):
        self.assertFalse(source_canary_enabled({},self.now))
        self.assertTrue(source_canary_enabled(self.config,self.now))
        self.assertTrue(source_canary_enabled(self.config,self.now+119.9))
        self.assertFalse(source_canary_enabled(self.config,self.now-0.1))
        self.assertFalse(source_canary_enabled(self.config,self.now+120))
        for now in (True,'1800000000',math.inf,-math.inf,math.nan):
            self.assertFalse(source_canary_enabled(self.config,now))

    def test_window_configuration_is_strict(self):
        for config in (
                dict(self.config,FREEZER_SOURCE_CANARY_ENABLED=True),
                dict(self.config,FREEZER_SOURCE_CANARY_END_UTC=str(self.now)),
                dict(self.config,FREEZER_SOURCE_CANARY_END_UTC=str(self.now+121)),
                dict(self.config,FREEZER_SOURCE_CANARY_START_UTC=self.now),
                dict(self.config,FREEZER_SOURCE_CANARY_START_UTC=' 1800000000'),
                dict(self.config,FREEZER_SOURCE_CANARY_START_UTC='１８００００００００')):
            self.assertFalse(source_canary_enabled(config,self.now))

    def test_default_environment_and_clock_resolve_without_capture(self):
        with patch.dict('os.environ',{},clear=True),patch('source_quality_canary.time.time',return_value=self.now):
            self.assertFalse(source_canary_enabled())
        with patch.dict('os.environ',self.config,clear=True),patch('source_quality_canary.time.time',return_value=self.now):
            self.assertTrue(source_canary_enabled())

    def test_outside_window_never_captures(self):
        for config,now in (({},self.now),(self.config,self.now+120),
                           (dict(self.config,FREEZER_SOURCE_CANARY_END_UTC=str(self.now+121)),self.now)):
            capture=Mock()
            with self.assertRaisesRegex(ValueError,'^SOURCE_QUALITY_CANARY_DISABLED$'):
                source_quality_sample(self.data,self.key,config,now,capture)
            capture.assert_not_called()

    def test_both_profiles_native_dimensions_hash_and_legacy_isolation(self):
        for attribute in (1,2):
            for width,height in ((640,360),(1280,720),(1920,1080)):
                raw=jpeg(width,height)
                capture=Mock(return_value=raw)
                result=source_quality_sample(dict(self.data,video_attribute=attribute),self.key,
                                             self.config,self.now,capture)
                self.assertEqual(result['status'],'SOURCE_QUALITY_SAMPLE_READY')
                self.assertEqual(result['purpose'],'manual_source_quality_only')
                self.assertEqual(result['requested_video_attribute'],attribute)
                self.assertEqual(result['observed_dimensions'],dict(width=width,height=height))
                self.assertEqual(base64.b64decode(result['image_b64']),raw)
                self.assertEqual(result['image_sha256'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(result['fingerprint'],result['image_sha256'][:16])
                self.assertIsNone(result['reading'])
                self.assertFalse(result['validated'])
                self.assertFalse(result['monitoring_enabled'])
                self.assertFalse(result['fresh_frame_verified'])
                self.assertNotIn('candidate',result)
                self.assertNotIn('diagnostics',result)
                self.assertEqual(capture.call_args.args[1],'123')
                self.assertEqual(capture.call_args.kwargs,dict(decoder=extract_calibration_jpeg,
                                                              video_attribute=attribute))
                self.assertNotIn('video_attribute',capture.call_args.args[0])

    def test_request_attribute_intent_and_exact_keys(self):
        bad=[dict(self.data,video_attribute=value) for value in (True,False,0,3,'1',1.0,None)]
        bad.extend((dict(self.data,intent='capture'),dict(self.data,reading=-82),
                    {key:value for key,value in self.data.items() if key!='intent'}))
        for data in bad:
            capture=Mock()
            with self.assertRaisesRegex(ValueError,'^SOURCE_QUALITY_REQUEST_INVALID$'):
                source_quality_sample(data,self.key,self.config,self.now,capture)
            capture.assert_not_called()

    def test_shared_capture_lock_prevents_parallel_camera_request(self):
        capture=Mock(return_value=jpeg())
        CAPTURE_LOCK.acquire()
        try:
            result=source_quality_sample(self.data,self.key,self.config,self.now,capture)
        finally:
            CAPTURE_LOCK.release()
        self.assertEqual(result['status'],'CAPTURE_BUSY')
        self.assertNotIn('image_b64',result)
        capture.assert_not_called()

    def test_envelope_and_device_format_rejected_before_capture(self):
        for data in (dict(self.data,envelope='bad'),dict(self.data,expected_device_id='other'),
                     dict(self.data,revision=True)):
            capture=Mock()
            with self.assertRaisesRegex(ValueError,'^SESSION_OR_ID_REJECTED$'):
                source_quality_sample(data,self.key,self.config,self.now,capture)
            capture.assert_not_called()

    def test_expired_session_rejected_inside_enabled_window(self):
        expired=seal(json.dumps(dict(region='sg',obtained_at=self.now-100,expires_in=100)).encode(),
                     self.key,SESSION_SCOPE,1)
        capture=Mock()
        with self.assertRaisesRegex(ValueError,'^SESSION_OR_ID_REJECTED$'):
            source_quality_sample(dict(self.data,envelope=expired),self.key,self.config,self.now,capture)
        capture.assert_not_called()

    def test_wrong_identity_fails_without_returning_image_or_reading(self):
        capture=Mock(side_effect=ValueError('TARGET_IDENTITY_MISMATCH'))
        result=source_quality_sample(self.data,self.key,self.config,self.now,capture)
        self.assertEqual(result['status'],'TARGET_IDENTITY_MISMATCH')
        self.assertNotIn('image_b64',result)
        self.assertNotIn('reading',result)

    def test_malformed_unexpected_resolution_or_legacy_result_is_rejected(self):
        for raw in (b'bad',jpeg(800,600),dict(reading=-82,image_b64='private')):
            with patch('builtins.print'):
                result=source_quality_sample(self.data,self.key,self.config,self.now,Mock(return_value=raw))
            self.assertEqual(result['status'],'FRAME_DECODE_FAILED')
            self.assertNotIn('image_b64',result)
            self.assertNotIn('reading',result)

    def test_default_capture_binding_remains_inside_guard_and_lock(self):
        with patch('source_quality_canary.capture',return_value=jpeg()) as capture:
            result=source_quality_sample(self.data,self.key,self.config,self.now)
        self.assertEqual(result['status'],'SOURCE_QUALITY_SAMPLE_READY')
        capture.assert_called_once()
