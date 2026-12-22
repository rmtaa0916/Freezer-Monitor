import unittest
from unittest.mock import patch
import sys
from types import SimpleNamespace

import numpy as np
from digit_candidate import PATTERNS
from reflection_shadow import POINTS, _holes_visible, inspect, inspect_full_frame, observe

PIXELS = ((30,120,80,178),(90,120,140,178),(150,130,184,166))
ROIS = [[x/640,y/360,X/640,Y/360] for x,y,X,Y in PIXELS]


def _frame(tens, units, sign=True):
    rgb=np.zeros((360,640,3),dtype=np.uint8)
    for (x,y,X,Y), digit in zip(PIXELS, (units,tens,None)):
        a=np.zeros((Y-y,X-x),dtype=np.uint8)
        if digit is None:
            if sign:
                a[15:22,7:27]=110
        else:
            for bit,(u,v) in zip(PATTERNS[digit],POINTS):
                if bit=='1':
                    j,i=round(u*a.shape[1]),round(v*a.shape[0])
                    a[i-5:i+6,j-5:j+6]=120
        rgb[y:Y,x:X,0]=a[:,::-1]
    return rgb


def _full_frame_reflection():
    rgb=np.zeros((360,640,3),dtype=np.uint8)
    # A reflected "28-" is the camera view of an actual -85 display.
    def draw(x,y,digit):
        w,h,t=40,60,8
        rects=((x+t,y,x+w-t,y+t),(x+w-t,y+t,x+w,y+h//2),
               (x+w-t,y+h//2,x+w,y+h-t),(x+t,y+h-t,x+w-t,y+h),
               (x,y+h//2,x+t,y+h-t),(x,y+t,x+t,y+h//2),
               (x+t,y+h//2-t//2,x+w-t,y+h//2+t//2))
        for bit,(x0,y0,x1,y1) in zip(PATTERNS[digit],rects):
            if bit=='1':
                rgb[y0:y1,x0:x1]=(200,20,20)
    draw(210,80,2)
    draw(258,80,8)
    rgb[105:115,310:333]=(200,20,20)
    return rgb


def _full_frame_value(value):
    """Draw a mirrored two-digit display over a full frame, including thin 1s."""
    rgb=np.zeros((360,640,3),dtype=np.uint8)
    def mirrored(digit):
        bits=list(PATTERNS[digit])
        bits[1],bits[5]=bits[5],bits[1]
        bits[2],bits[4]=bits[4],bits[2]
        return ''.join(bits)
    def draw(x,y,digit):
        w,h,t=40,60,8
        rects=((x+t,y,x+w-t,y+t),(x+w-t,y+t,x+w,y+h//2),
               (x+w-t,y+h//2,x+w,y+h-t),(x+t,y+h-t,x+w-t,y+h),
               (x,y+h//2,x+t,y+h-t),(x,y+t,x+t,y+h//2),
               (x+t,y+h//2-t//2,x+w-t,y+h//2+t//2))
        for bit,(x0,y0,x1,y1) in zip(digit,rects):
            if bit=='1': rgb[y0:y1,x0:x1]=(200,20,20)
    tens,units=divmod(value,10)
    draw(210,80,mirrored(units))
    draw(258,80,mirrored(tens))
    rgb[105:115,310:333]=(200,20,20)
    return rgb


@patch.dict("os.environ", {"FREEZER_REFLECTION_ORIENTATION": "horizontal"})
class ReflectionTests(unittest.TestCase):
    def test_unmirrors_digits_without_assuming_eighty(self):
        for value in (80,79,46,61):
            r=inspect(_frame(*divmod(value,10)),ROIS)
            self.assertEqual(r,dict(status='REFLECTION_CANDIDATE',candidate=-value,validated=True))

    def test_segment_templates_cover_every_digit_in_both_positions(self):
        for value in range(1,100):
            with self.subTest(value=value):
                self.assertEqual(inspect(_frame(*divmod(value,10)),ROIS),
                                 dict(status='REFLECTION_CANDIDATE',candidate=-value,validated=True))

    def test_no_sign_no_value(self):
        self.assertIsNone(inspect(_frame(8,0,False),ROIS)['candidate'])

    def test_full_frame_finds_reflection_without_enrolled_boxes(self):
        self.assertEqual(inspect_full_frame(_full_frame_reflection()),
                         dict(status='REFLECTION_CANDIDATE',candidate=-85,validated=True))

    def test_full_frame_search_accepts_thin_reflected_one_in_context(self):
        self.assertEqual(inspect_full_frame(_full_frame_value(81)),
                         dict(status='REFLECTION_CANDIDATE',candidate=-81,validated=True))

    def test_full_frame_search_identifies_all_digits_without_fixed_rois(self):
        for value in range(1,100):
            with self.subTest(value=value):
                self.assertEqual(inspect_full_frame(_full_frame_value(value)),
                                 dict(status='REFLECTION_CANDIDATE',candidate=-value,validated=True))

    def test_glare_and_grayscale_rejected(self):
        a=_frame(8,0)
        a[120:178,30:80,0]=125
        self.assertIsNone(inspect(a,ROIS)['candidate'])
        a=_frame(8,0)
        a[:]=a[:,:,:1]
        self.assertIsNone(inspect(a,ROIS)['candidate'])

    def test_enclosed_holes_with_halo_preserve_local_contrast(self):
        a=np.full((55,46), 45, dtype=np.int16)
        a[:,6:14]=60
        a[:,32:40]=59
        self.assertTrue(_holes_visible(a, PATTERNS[8], 35))
        # Filled or blurred-together interiors, missing wall, or a mask
        # without the enclosed shape must not pass the local fallback.
        self.assertFalse(_holes_visible(np.full_like(a, 60), PATTERNS[8], 35))
        b=a.copy()
        b[:,32:40]=46
        self.assertFalse(_holes_visible(b, PATTERNS[8], 35))
        c=a.copy()
        c[34:43,32:40]=45
        self.assertTrue(_holes_visible(c, PATTERNS[8], 35))
        self.assertFalse(_holes_visible(a, PATTERNS[5], 35))

    def test_unenrolled_geometry_rejected(self):
        a=_frame(8,0)
        for boxes in (None,ROIS[::-1],[[0,0,1,1]]*3):
            self.assertIsNone(inspect(a,boxes)['candidate'])

    def test_invalid_frame_is_ignored(self):
        fake_ffmpeg=SimpleNamespace(get_ffmpeg_exe=lambda:'ffmpeg')
        with patch.dict(sys.modules,{'imageio_ffmpeg':fake_ffmpeg}), \
             patch('reflection_shadow.jpeg_metadata',return_value={'status':'JPEG_DIMENSIONS_OBSERVED','width':1,'height':1}), \
             patch('reflection_shadow.subprocess.run') as decode, patch('builtins.print') as log:
            observe(b'not-a-frame',{})
        decode.assert_not_called()
        log.assert_not_called()
