import unittest
import numpy as np
from unittest.mock import patch
from native_digit_shadow import native, native_crop, shadow_pair, bank
from native_resolution import inspect_native
from display_diagnostics import LEFT,RIGHT
A=dict(status='ALIGNMENT_OK',dx=0.,dy=0.,scale=1.,angle=0.)
class NativeDigitShadowTests(unittest.TestCase):
    def test_identity_crop_at_both_scales(self):
        for s in (2,3):
            frame=np.random.default_rng(7).integers(0,256,(360*s,640*s),dtype=np.uint8)
            x,y,x2,y2=LEFT
            np.testing.assert_array_equal(native_crop(frame,LEFT,A),frame[y*s:y2*s,x*s:x2*s])
    def test_bad_alignment_and_dimensions(self):
        for frame,a in ((np.zeros((720,1280),np.uint8),dict(status='ALIGNMENT_FAILED')),(np.zeros((360,640),np.uint8),A)):
            self.assertIsNone(shadow_pair(frame,a)['candidate'])
    def test_blank_and_random_rejected(self):
        rng=np.random.default_rng(42)
        for s in (2,3):
            for w in (8,9):
                self.assertIsNone(native(np.zeros((11*s,w*s),np.uint8),w,s))
                for i in range(8):
                    self.assertIsNone(native(rng.integers(0,256,(11*s,w*s),dtype=np.uint8),w,s))
    def test_pair_is_shadow_only(self):
        frame=np.zeros((720,1280),np.uint8)
        with patch('native_digit_shadow.native',side_effect=[8,1]):
            r=shadow_pair(frame,A)
        self.assertEqual(r['candidate'],81);self.assertTrue(r['shadow_only']);self.assertFalse(r['validated'])
    def test_higher_resolution_never_releases_candidate(self):
        fake=dict(status='CALIBRATION_ONLY',reading=None,fresh_frame_verified=False,alignment=A,recognition=dict(status='ADVISORY_CANDIDATE',candidate=80,validated=False))
        with patch('native_resolution.decode_native',return_value=np.zeros((720,1280),np.uint8)),patch('native_resolution.inspect_gray',return_value=fake),patch('native_digit_shadow.shadow_pair',return_value=dict(candidate=81,validated=False,shadow_only=True)):
            r=inspect_native(b'fake')
        self.assertIsNone(r['recognition']['candidate']);self.assertIsNone(r['reading']);self.assertFalse(r['fresh_frame_verified'])
        self.assertEqual(r['native_shadow_recognition']['candidate'],81)
