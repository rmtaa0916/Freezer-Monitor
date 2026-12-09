import unittest
import numpy as np
from unittest.mock import patch
from recalibration_profile_shadow import enroll
from native_profile_shadow import inspect_profile_native
class NativeProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame=np.random.default_rng(99).integers(30,225,(90,160),dtype=np.uint8).repeat(4,0).repeat(4,1)
        cls.profile=enroll(cls.frame.tobytes(),-73,-4)
    def test_native_mapping_and_no_reading(self):
        native=self.frame.repeat(2,0).repeat(2,1)
        candidate={'status':'SHADOW_CANDIDATE','candidate':80,'validated':False,'shadow_only':True}
        with patch('native_profile_shadow.decode_native',return_value=native),patch('native_profile_shadow.shadow_pair',return_value=candidate) as recognize:
            r=inspect_profile_native(b'synthetic',self.profile)
        self.assertEqual(r['status'],'SHADOW_PROFILE_ALIGNED')
        self.assertEqual(r['native_dimensions'],[1280,720])
        self.assertEqual(recognize.call_args.args[1]['dx'],-73)
        self.assertEqual(recognize.call_args.args[1]['dy'],-4)
        self.assertIsNone(r['reading']);self.assertFalse(r['fresh_frame_verified'])
    def test_unrelated_frame_never_calls_recognizer(self):
        with patch('native_profile_shadow.decode_native',return_value=np.zeros((720,1280),dtype=np.uint8)),patch('native_profile_shadow.shadow_pair') as recognize:
            r=inspect_profile_native(b'synthetic',self.profile)
        recognize.assert_not_called()
        self.assertEqual(r['status'],'SHADOW_PROFILE_UNCERTAIN')
    def test_invalid_profile_rejected(self):
        with patch('native_profile_shadow.decode_native',return_value=self.frame.repeat(2,0).repeat(2,1)):
            with self.assertRaises(ValueError):inspect_profile_native(b'synthetic',dict(self.profile,validated=True))
