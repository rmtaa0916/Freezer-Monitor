import unittest
import numpy as np
from unittest.mock import patch
from image_quality import assess
from calibration_capture import diagnose
class ImageQualityTests(unittest.TestCase):
    def test_dark_with_timestamp_overlay(self):
        a=np.zeros((360,640),dtype=np.uint8);a[:12,:160]=255
        r=assess(a.tobytes())
        self.assertIn('SCENE_MOSTLY_DARK',r['flags'])
        self.assertIn('SCENE_LOW_EDGE_ENERGY',r['flags'])
        self.assertFalse(r['validated'])
    def test_white(self):
        self.assertIn('SCENE_MOSTLY_BRIGHT',assess(bytes([255])*230400)['flags'])
    def test_textured_scene(self):
        a=np.random.default_rng(23).integers(35,220,(360,640),dtype=np.uint8)
        self.assertEqual(assess(a.tobytes())['flags'],['NO_HEURISTIC_FLAG'])
    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):assess(b'bad')
    def test_metrics_failure_does_not_change_response(self):
        response={'status':'CALIBRATION_ONLY','alignment':{'status':'ALIGNMENT_FAILED'}}
        with patch('calibration_capture.decode_gray',return_value=bytes(230400)),patch('calibration_capture.inspect_gray',return_value=response),patch('image_quality.quality_log',side_effect=RuntimeError),patch('builtins.print'):
            self.assertEqual(diagnose(b'jpeg',None),response)
