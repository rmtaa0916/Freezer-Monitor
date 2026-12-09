import unittest
import numpy as np
from panel_alignment import WIDTH,HEIGHT,BOXES,CENTER,make_reference,locate,aligned_crop
from display_diagnostics import inspect_gray,LEFT

class AlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng=np.random.default_rng(12345)
        # Smooth, reproducible spatial texture; no real camera image in tests.
        coarse=rng.integers(0,256,(HEIGHT//4,WIDTH//4),dtype=np.uint8)
        cls.base=np.repeat(np.repeat(coarse,4,axis=0),4,axis=1)
        cls.ref=make_reference(cls.base.tobytes())
    def moved(self,dx,dy,scale=1,angle=0):
        yy,xx=np.indices(self.base.shape)
        a=np.deg2rad(angle)
        x=(xx-CENTER[0]-dx)/scale
        y=(yy-CENTER[1]-dy)/scale
        sx=np.rint(CENTER[0]+np.cos(a)*x+np.sin(a)*y).astype(int)
        sy=np.rint(CENTER[1]-np.sin(a)*x+np.cos(a)*y).astype(int)
        valid=(sx>=0)&(sx<WIDTH)&(sy>=0)&(sy<HEIGHT)
        result=np.zeros_like(self.base)
        result[valid]=self.base[sy[valid],sx[valid]]
        return result.tobytes()
    def test_identity(self):
        r=locate(self.base.tobytes(),self.ref)
        self.assertEqual(r["status"],"ALIGNMENT_OK")
        self.assertEqual(r["dx"],0)
        self.assertEqual(r["dy"],0)
    def test_translation(self):
        r=locate(self.moved(8,-4),self.ref)
        self.assertEqual(r["status"],"ALIGNMENT_OK")
        self.assertEqual((r["dx"],r["dy"]),(8,-4))
        self.assertEqual(aligned_crop(self.moved(8,-4),LEFT,r),
                         aligned_crop(self.base.tobytes(),LEFT,locate(self.base.tobytes(),self.ref)))
    def test_rotation_and_scale(self):
        r=locate(self.moved(8,4,1.03,1.5),self.ref)
        self.assertEqual(r["status"],"ALIGNMENT_OK")
        self.assertAlmostEqual(r["scale"],1.03,places=2)
        self.assertAlmostEqual(r["angle"],1.5,places=1)
    def test_moderate_camera_drift_recovers_without_relaxing_confidence(self):
        for dx,dy in ((0,22),(28,20),(-28,-20),(0,28)):
            with self.subTest(dx=dx,dy=dy):
                r=locate(self.moved(dx,dy),self.ref)
                self.assertEqual(r['status'],'ALIGNMENT_OK')
                self.assertEqual((r['dx'],r['dy']),(dx,dy))
                self.assertGreaterEqual(r['score'],.83)
                self.assertGreaterEqual(min(r['anchor_scores']),.72)
                self.assertGreaterEqual(r['margin'],.035)
    def test_unrelated_panel_texture_rejected(self):
        rng=np.random.default_rng(998)
        frame=rng.integers(0,256,(HEIGHT,WIDTH),dtype=np.uint8)
        self.assertEqual(locate(frame.tobytes(),self.ref)['status'],'ALIGNMENT_FAILED')
    def test_blank_and_large_displacement_rejected(self):
        for frame in (bytes(WIDTH*HEIGHT),self.moved(60,45)):
            self.assertEqual(locate(frame,self.ref)["status"],"ALIGNMENT_FAILED")
    def test_blocked_anchor_rejected(self):
        blocked=self.base.copy()
        x,y,x2,y2=BOXES[1]
        blocked[y:y2,x:x2]=0
        self.assertEqual(locate(blocked.tobytes(),self.ref)["status"],"ALIGNMENT_FAILED")
    def test_failed_alignment_has_no_digit_metrics(self):
        result=inspect_gray(bytes(WIDTH*HEIGHT),self.ref)
        self.assertIsNone(result["reading"])
        self.assertNotIn("left",result)
        self.assertFalse(result["fresh_frame_verified"])
    def test_no_low_texture_enrollment(self):
        with self.assertRaises(ValueError): make_reference(bytes(WIDTH*HEIGHT))
    def test_invalid_reference(self):
        with self.assertRaises(ValueError): locate(self.base.tobytes(),"not a reference")
