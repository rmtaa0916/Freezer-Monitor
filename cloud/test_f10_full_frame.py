"""F10 offline regression, no camera, private data, or network."""
import base64,hashlib,os,unittest
from unittest.mock import patch
import cv2
import numpy as np
import panel_profile_f10 as f
import panel_profile_f09 as old
import calibration_capture as c
from digit_candidate import bank

def fixture():
    rng=np.random.default_rng(103)
    image=np.full((360,640),65,np.uint8)
    for i in range(150):
        x=int(rng.integers(150,510));y=int(rng.integers(17,118))
        cv2.circle(image,(x,y),int(rng.integers(1,6)),int(rng.integers(80,245)),-1)
    return image

def reference(image):
    ok,buf=cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,85])
    assert ok
    b=buf.tobytes()
    return 'F10:'+hashlib.sha256(b).hexdigest()+':'+base64.b64encode(b).decode()+':'+old.enroll(image.tobytes())[4:]

class FullFrameTests(unittest.TestCase):
    def test_reference_hash_and_dimensions(self):
        image=fixture();ref=reference(image)
        jpeg,fallback=f.reference_parts(ref)
        self.assertTrue(fallback.startswith('F09:'))
        self.assertEqual(len(hashlib.sha256(jpeg).hexdigest()),64)
        with self.assertRaises(ValueError):
            f.reference_parts('F10:'+'0'*64+':'+ref.split(':',3)[2]+':'+ref.split(':',3)[3])
    def test_full_frame_translation_and_rotation(self):
        image=fixture()
        transforms=[np.float64([[1,0,-90],[0,1,120],[0,0,1]])]
        A=cv2.getRotationMatrix2D((334,55),25,1);A[:,2]+=[-30,145]
        transforms.append(np.vstack([A,[0,0,1]]))
        for H in transforms:
            frame=cv2.warpPerspective(image,H,(640,360))
            a,rect=f.locate(image,frame)
            self.assertEqual(a['status'],'ALIGNMENT_OK',a)
            self.assertGreater(a['displacement_px'],80)
            self.assertIsNotNone(rect)
    def test_perspective_and_no_blank_match(self):
        image=fixture()
        H=cv2.getPerspectiveTransform(f.PANEL,np.float32([[140,90],[480,72],[501,157],[163,175]]))
        a,rect=f.locate(image,cv2.warpPerspective(image,H,(640,360)))
        self.assertEqual(a['status'],'ALIGNMENT_OK',a)
        self.assertGreater(a['displacement_px'],50)
        a,rect=f.locate(image,np.zeros_like(image))
        self.assertEqual(a['status'],'ALIGNMENT_FAILED')
        self.assertIsNone(rect)
    def test_native_digit_and_low_contrast(self):
        image=np.zeros((360,640),np.uint8)
        box=old.LEFT;x,y,X,Y=box
        templates,labels=bank(9,11)
        t=templates[np.flatnonzero(labels==8)[100]].reshape(11,9)
        image[y:Y,x:X]=np.rint(t*220).astype(np.uint8)
        q=f.native_digit(image,np.eye(3),box)
        self.assertEqual(q['hypothesis'],8)
        self.assertEqual(q['native_pixels'],99)
        self.assertEqual(f.native_digit(np.zeros_like(image),np.eye(3),box)['status'],'DIGIT_LOW_CONTRAST')
    def test_conflicting_predictions_never_accepted(self):
        a=dict(status='ADVISORY_CANDIDATE',candidate=80)
        b=dict(status='ADVISORY_CANDIDATE',candidate=84)
        q=f.reconcile_digits(a,b)
        self.assertIsNone(q['candidate'])
        self.assertFalse(q['validated'])
    def test_cropped_geometry_does_not_fall_back(self):
        image=fixture();ref=reference(image)
        with patch.object(f,'locate',return_value=({'status':'ALIGNMENT_FAILED','reason':'PANEL_OUT_OF_FRAME'},None)),patch.object(old,'inspect',side_effect=AssertionError('unsafe fallback')):
            q=f.inspect(image.tobytes(),ref)
        self.assertIsNone(q['reading'])
        self.assertNotIn('recognition',q)
    def test_disabled_integrated_route_rejects_before_capture(self):
        ref=reference(fixture())
        data=dict(revision=1,envelope='unused',expected_device_id='123',alignment_reference=ref,previous_clock=None)
        with patch.dict(os.environ,{'FREEZER_FULL_FRAME_F10_ENABLED':'0'}),patch.object(c,'session_readiness') as cap:
            with self.assertRaisesRegex(ValueError,'F10_NOT_ENABLED'):
                c.integrated_check(data,b'')
            cap.assert_not_called()

if __name__=='__main__':unittest.main()
