import unittest
import numpy as np
from digit_candidate import bank
from glare_digit_shadow import classify_shadow
class GlareTests(unittest.TestCase):
    def test_flat_and_bad_input(self):
        for raw in (b'',bytes(99),bytes([255])*99,bytes([100])*99):
            self.assertIsNone(classify_shadow(raw,9,11)['candidate'])
    def test_excessive_saturation(self):
        a=np.zeros(99,dtype=np.uint8);a[:60]=255
        r=classify_shadow(a.tobytes(),9,11)
        self.assertIsNone(r['candidate'])
        self.assertGreater(r['saturated_fraction'],.45)
    def test_template_candidate_never_validated(self):
        b,l=bank(9,11)
        a=np.rint(30+180*b[np.flatnonzero(l==7)[0]]).astype(np.uint8)
        r=classify_shadow(a.tobytes(),9,11)
        self.assertIn(r['candidate'],(7,None))
        self.assertFalse(r['validated']);self.assertTrue(r['shadow_only'])
    def test_noise_rejected(self):
        rng=np.random.default_rng(77)
        for _ in range(8):
            a=rng.integers(0,256,99,dtype=np.uint8)
            self.assertIsNone(classify_shadow(a.tobytes(),9,11)['candidate'])
