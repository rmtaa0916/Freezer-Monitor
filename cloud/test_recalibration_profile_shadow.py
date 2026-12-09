import unittest
import numpy as np
from unittest.mock import patch
from recalibration_profile_shadow import reframe,enroll,inspect,inside_raw
class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame=np.random.default_rng(219).integers(30,225,(90,160),dtype=np.uint8).repeat(4,0).repeat(4,1)
        cls.gray=cls.frame.tobytes()
    def test_new_framing_maps_to_existing_digit_regions(self):
        a=np.frombuffer(reframe(self.gray,-73,-4),dtype=np.uint8).reshape(360,640)
        np.testing.assert_array_equal(a[41:52,381:390],self.frame[37:48,308:317])
        np.testing.assert_array_equal(a[41:52,390:398],self.frame[37:48,317:325])
        self.assertTrue((a[:4,:]==0).all())
    def test_profile_uses_raw_timestamp_and_never_releases_reading(self):
        profile=enroll(self.gray,-73,-4)
        candidate={'status':'ADVISORY_CANDIDATE','candidate':79,'validated':False}
        with patch('recalibration_profile_shadow.clock_candidate',return_value='raw-clock') as clock,patch('recalibration_profile_shadow.recognize_aligned_pair',return_value=candidate):
            r=inspect(self.gray,profile)
        clock.assert_called_once_with(self.gray)
        self.assertEqual(r['status'],'SHADOW_PROFILE_ALIGNED')
        self.assertEqual(r['shadow_recognition']['candidate'],79)
        self.assertIsNone(r['reading']);self.assertFalse(r['fresh_frame_verified'])
    def test_rejects_wrong_scene(self):
        profile=enroll(self.gray,-73,-4)
        r=inspect(bytes(230400),profile)
        self.assertEqual(r['status'],'SHADOW_PROFILE_UNCERTAIN')
        self.assertNotIn('shadow_recognition',r)
    def test_rejects_out_of_frame_and_validated_profile(self):
        for x,y in ((-144,0),(0,-96),(True,0),(0,1.5)):
            with self.assertRaises(ValueError):reframe(self.gray,x,y)
        profile=enroll(self.gray,-73,-4);profile['validated']=True
        with self.assertRaises(ValueError):inspect(self.gray,profile)
    def test_no_padding_used_for_recognition(self):
        a=dict(dx=0,dy=-32,scale=1.,angle=0.)
        self.assertFalse(inside_raw(a,-73,-4))
