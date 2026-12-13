import unittest
import cv2
import numpy as np
import native_snapshot_geometry as m

class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.reference=np.full((360,640),45,np.uint8)
        rng=np.random.default_rng(115)
        for x,y,X,Y in m.ANCHORS:
            for _ in range(50):
                a,b=int(rng.integers(x+4,X-4)),int(rng.integers(y+4,Y-4))
                cv2.circle(self.reference,(a,b),int(rng.integers(2,5)),int(rng.integers(80,255)),-1)
        self.H=np.float64([[1.55,.045,12],[-.025,1.58,20],[.000025,-.00001,1]])
        self.frame=cv2.warpPerspective(self.reference,self.H,m.TARGET_SIZE)
    def test_localized(self):
        r=m.locate_native(self.reference,self.frame)
        self.assertEqual(r['status'],'SHADOW_GEOMETRY_LOCALIZED',r)
        expected=cv2.perspectiveTransform(m.DIGITS.reshape(1,-1,2),self.H)[0]
        self.assertLess(np.max(np.linalg.norm(np.array(r['digit_quad'])-expected,axis=1)),3)
        self.assertIsNone(r['reading']);self.assertFalse(r['validated']);self.assertFalse(r['fresh_frame_verified'])
    def test_wrong_dimensions(self):
        self.assertEqual(m.locate_native(self.reference,self.reference)['reason'],'DIMENSIONS_INVALID')
    def test_blank(self):
        self.assertEqual(m.locate_native(self.reference,np.zeros_like(self.frame))['status'],'SHADOW_GEOMETRY_UNCERTAIN')
    def test_missing_anchor(self):
        ref=self.reference.copy();x,y,X,Y=m.ANCHORS[1];ref[y:Y,x:X]=45
        frame=cv2.warpPerspective(ref,self.H,m.TARGET_SIZE)
        self.assertEqual(m.locate_native(self.reference,frame)['status'],'SHADOW_GEOMETRY_UNCERTAIN')
if __name__=='__main__':unittest.main()
