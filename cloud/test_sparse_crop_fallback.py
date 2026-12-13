import unittest
import numpy as np
from digit_candidate import bank
from display_diagnostics import LEFT, RIGHT, inspect_gray
from panel_alignment import make_reference


class SparseCropSmoke(unittest.TestCase):
    def test_shifted_panel(self):
        rng=np.random.default_rng(99)
        base=np.full((360,640),70,np.uint8)
        base[15:120,130:520]=rng.integers(20,240,(105,390),dtype=np.uint8)
        for box,digit in ((LEFT,7),(RIGHT,4)):
            x,y,X,Y=box
            b,l=bank(X-x,Y-y); ids=np.flatnonzero(l==digit)
            base[y:Y,x:X]=np.rint(20+220*b[ids[len(ids)//2]]).astype(np.uint8).reshape(Y-y,X-x)
        ref=make_reference(base.tobytes())
        moved=np.full_like(base,70)
        moved[57:162,213:603]=base[15:120,130:520]
        result=inspect_gray(moved.tobytes(),ref)
        self.assertEqual(result['alignment']['method'],'SPARSE_TRANSLATION_FALLBACK',result)
        self.assertEqual(result['recognition']['candidate'],74,result)
        self.assertFalse(result['recognition']['validated'])
        self.assertIsNone(result['reading'])
        self.assertFalse(result['fresh_frame_verified'])
