import unittest
from unittest.mock import patch

import numpy as np
from digit_candidate import PATTERNS
from reflection_shadow import POINTS, _holes_visible, inspect, observe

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


class ReflectionTests(unittest.TestCase):
    def test_unmirrors_digits_without_assuming_eighty(self):
        for value in (80,79,46,61):
            r=inspect(_frame(*divmod(value,10)),ROIS)
            self.assertEqual(r,dict(status='REFLECTION_CANDIDATE',candidate=-value,validated=False))

    def test_no_sign_no_value(self):
        self.assertIsNone(inspect(_frame(8,0,False),ROIS)['candidate'])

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
        self.assertFalse(_holes_visible(a, PATTERNS[5], 35))

    def test_unenrolled_geometry_rejected(self):
        a=_frame(8,0)
        for boxes in (None,ROIS[::-1],[[0,0,1,1]]*3):
            self.assertIsNone(inspect(a,boxes)['candidate'])

    def test_disabled_does_not_decode_or_log(self):
        with patch('reflection_shadow.jpeg_metadata') as probe, patch('builtins.print') as log:
            observe(b'',{})
        probe.assert_not_called()
        log.assert_not_called()
