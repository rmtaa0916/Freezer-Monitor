import unittest
import numpy as np
from panel_alignment import make_reference,BOXES
from anchor_consensus_shadow import search
class AnchorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=np.random.default_rng(141).integers(30,220,(360,640),dtype=np.uint8)
        cls.ref=make_reference(cls.base.tobytes())
    def moved(self,x,y):
        return np.roll(self.base,(y,x),axis=(0,1))
    def test_beyond_existing_search(self):
        r=search(self.moved(104,52).tobytes(),self.ref)
        self.assertEqual(r['status'],'SHADOW_GEOMETRY_CANDIDATE')
        self.assertEqual(r['params'][:2],[104.,52.])
        self.assertFalse(r['validated'])
    def test_brightness_change(self):
        a=np.clip(self.moved(-64,24).astype(float)*.6+35,0,255).astype(np.uint8)
        self.assertEqual(search(a.tobytes(),self.ref)['params'][:2],[-64.,24.])
    def test_blank_and_noise(self):
        for a in (bytes(230400),np.random.default_rng(54).integers(0,256,(360,640),dtype=np.uint8).tobytes()):
            self.assertEqual(search(a,self.ref)['status'],'SHADOW_GEOMETRY_UNCERTAIN')
    def test_occlusion_requires_all_three_anchors(self):
        a=self.moved(40,20)
        x,y,x2,y2=BOXES[1];a[y+20:y2+20,x+40:x2+40]=0
        self.assertEqual(search(a.tobytes(),self.ref)['status'],'SHADOW_GEOMETRY_UNCERTAIN')

    def test_quantized_plateau_remains_uncertain(self):
        a=np.random.default_rng(141).integers(30,220,(90,160),dtype=np.uint8).repeat(4,0).repeat(4,1)
        ref=make_reference(a.tobytes())
        result=search(np.roll(a,(52,104),axis=(0,1)).tobytes(),ref)
        self.assertEqual(result['status'],'SHADOW_GEOMETRY_UNCERTAIN')
