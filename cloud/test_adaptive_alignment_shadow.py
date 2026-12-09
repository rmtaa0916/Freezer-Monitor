import unittest
import numpy as np
from panel_alignment import make_reference,locate
from adaptive_alignment_shadow import shadow_search
class AdaptiveShadowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a=np.random.default_rng(142).integers(25,230,(90,160),dtype=np.uint8)
        cls.base=a.repeat(4,0).repeat(4,1)
        cls.ref=make_reference(cls.base.tobytes())
    def shifted(self,x,y):
        return np.roll(self.base,(y,x),axis=(0,1)).tobytes()
    def test_extended_shift(self):
        frame=self.shifted(52,20)
        self.assertEqual(locate(frame,self.ref)['status'],'ALIGNMENT_FAILED')
        r=shadow_search(frame,self.ref)
        self.assertEqual(r['status'],'SHADOW_GEOMETRY_CANDIDATE')
        self.assertEqual(r['params'][:2],[52.,20.])
        self.assertFalse(r['validated'])
    def test_blank_rejected(self):
        self.assertEqual(shadow_search(bytes(230400),self.ref)['status'],'SHADOW_GEOMETRY_UNCERTAIN')
    def test_unrelated_rejected(self):
        a=np.random.default_rng(43).integers(0,256,(360,640),dtype=np.uint8)
        self.assertEqual(shadow_search(a.tobytes(),self.ref)['status'],'SHADOW_GEOMETRY_UNCERTAIN')
