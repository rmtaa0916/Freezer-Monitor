import unittest
import numpy as np
from panel_profile_v2 import enroll,locate,inspect,crop,LEFT,RIGHT,BOXES
from panel_alignment import make_reference,locate as old_locate
class ProfileV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=np.random.default_rng(29).integers(20,240,(360,640),dtype=np.uint8)
        cls.raw=cls.a.tobytes()
        cls.ref=enroll(cls.raw)
    def test_current_profile_and_old_unchanged(self):
        self.assertEqual(locate(self.raw,self.ref)['status'],'ALIGNMENT_OK')
        self.assertEqual(old_locate(self.raw,make_reference(self.raw))['status'],'ALIGNMENT_OK')
    def test_independent_translation(self):
        a=np.roll(self.a,(12,-16),axis=(0,1)).tobytes()
        r=locate(a,self.ref)
        self.assertEqual(r['status'],'ALIGNMENT_OK')
        self.assertEqual((r['dx'],r['dy']),(-16.,12.))
    def test_occlusion_and_unrelated(self):
        for a in (bytes(230400),np.random.default_rng(55).integers(0,256,(360,640),dtype=np.uint8).tobytes()):
            r=inspect(a,self.ref)
            self.assertEqual(r['alignment']['status'],'ALIGNMENT_FAILED')
            self.assertNotIn('shadow_recognition',r)
            self.assertIsNone(r['reading'])
    def test_crops_and_no_published_reading(self):
        r=inspect(self.raw,self.ref)
        for box in (LEFT,RIGHT):
            x,y,x2,y2=box
            self.assertEqual(crop(self.raw,box,r['alignment']),self.a[y:y2,x:x2].tobytes())
        self.assertTrue(r['shadow_only'])
        self.assertFalse(r['validated'])
        self.assertIsNone(r['reading'])
    def test_bad_reference(self):
        with self.assertRaises(ValueError):locate(self.raw,'invalid')
