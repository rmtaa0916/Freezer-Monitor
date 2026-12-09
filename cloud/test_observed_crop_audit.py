import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from adaptive_digit_shadow import crop_diagnostics,LEFT,RIGHT

try:
    import cv2
except ImportError:
    cv2=None

if cv2 is not None:
    folder=Path(__file__).resolve().parents[1]/'experiments/perspective'
    sys.path.insert(0,str(folder))
    spec=importlib.util.spec_from_file_location('observed_crop_audit',folder/'audit_observed_crops.py')
    audit_module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit_module)

class CropDiagnosticTests(unittest.TestCase):
    def test_manual_coordinates_preserve_pixel_statistics_under_translation(self):
        rng=np.random.default_rng(830)
        original=np.zeros((360,640),np.uint8)
        original[125:140,359:383]=rng.integers(30,256,(15,24),dtype=np.uint8)
        shifted=np.roll(original,(-86,15),(0,1))
        self.assertEqual(crop_diagnostics(original),crop_diagnostics(shifted,left_box=(381,41,390,52),right_box=(390,41,398,52)))

    def test_bounds_type_and_crop_shape_are_strict(self):
        image=np.zeros((360,640),np.uint8)
        for box in ((0,0,9,11),(630,20,639,31),(366,127,374,138),(True,127,375,138),(366,127,375,)):
            if box==(630,20,639,31):
                self.assertEqual(len(crop_diagnostics(image,left_box=box)),5)
            else:
                with self.assertRaisesRegex(ValueError,'INVALID_DIGIT_BOX'):
                    crop_diagnostics(image,left_box=box)

    def test_bright_flat_patch_is_not_a_digit(self):
        result=crop_diagnostics(np.full((360,640),255,np.uint8))
        for crop in result:
            for key in ('left','right'):
                self.assertEqual(crop[key]['status'],'DIGIT_LOW_CONTRAST')
                self.assertEqual(crop[key]['near_white_pct'],100)

@unittest.skipIf(cv2 is None,'Offline audit requires optional OpenCV')
class CropAuditTests(unittest.TestCase):
    def test_fit_does_not_escape_as_a_reading_or_accuracy_claim(self):
        sample=dict(path='private.jpg',sha256='a'*64,left_box=list(LEFT),right_box=list(RIGHT))
        metric=dict(status='DIGIT_CANDIDATE',near_white_pct=40)
        crops=[dict(offset=[0,0],left=metric,right=metric)]*5
        with patch.object(audit_module,'load_image',return_value=np.zeros((360,640),np.uint8)),patch.object(audit_module,'crop_diagnostics',return_value=crops):
            report=audit_module.audit(dict(samples=[sample]))
            frame=report['frames'][0]
            self.assertEqual(frame['pair_fit_positions'],5)
            self.assertIsNone(frame['reading'])
            self.assertIsNone(report['temperature_accuracy'])
            self.assertFalse(frame['alignment_verified'])
            self.assertFalse(frame['validated'])
            self.assertNotIn('private.jpg',str(report))
            with self.assertRaisesRegex(ValueError,'DUPLICATE_SAMPLE'):
                audit_module.audit(dict(samples=[sample,sample]))
