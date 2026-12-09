import unittest,cv2,numpy as np
from perspective_panel_shadow import locate,PANEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng=np.random.default_rng(99);a=np.zeros((360,640),np.uint8)+70
        patch=rng.integers(20,240,(124,358),dtype=np.uint8)
        patch=cv2.GaussianBlur(patch,(3,3),.6)
        a[91:215,145:503]=patch;cls.a=a
    def test_translation_beyond_32(self):
        a=cv2.warpAffine(self.a,np.float32([[1,0,83],[0,1,42]]),(640,360),borderValue=70)
        r=locate(self.a,a);self.assertEqual(r['status'],'SHADOW_PANEL_LOCALIZED',r);self.assertGreater(r['displacement_px'],80);self.assertIsNone(r['reading'])
    def test_perspective(self):
        h=cv2.getPerspectiveTransform(PANEL,np.float32([[210,75],[562,92],[540,230],[195,210]]))
        a=cv2.warpPerspective(self.a,h,(640,360),borderValue=70)
        self.assertEqual(locate(self.a,a)['status'],'SHADOW_PANEL_LOCALIZED')
    def test_unrelated_and_occluded(self):
        a=self.a.copy();a[:, :350]=70
        for f in (a,np.zeros_like(a),np.random.default_rng(5).integers(0,256,a.shape,dtype=np.uint8)):
            self.assertEqual(locate(self.a,f)['status'],'PANEL_UNCERTAIN')
    def test_duplicate(self):
        a=self.a.copy();a[235:359,145:503]=a[91:215,145:503]
        self.assertEqual(locate(self.a,a)['status'],'PANEL_UNCERTAIN')
    def test_input(self):
        with self.assertRaises(ValueError):locate(self.a,self.a[:10])
