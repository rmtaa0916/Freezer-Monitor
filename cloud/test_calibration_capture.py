import base64
import json
import time
import unittest
from unittest.mock import Mock
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
from calibration_capture import calibration_sample

class CalibrationCaptureTests(unittest.TestCase):
    def setUp(self):
        self.key=b"k"*32
        self.data={"revision":1,"expected_device_id":"123",
                   "envelope":seal(json.dumps({"region":"sg","obtained_at":int(time.time()),"expires_in":3600}).encode(),self.key,SESSION_SCOPE,1)}
    def test_valid_sample(self):
        frame=b"\xff\xd8mock\xff\xd9"
        capture=Mock(return_value=frame)
        result=calibration_sample(self.data,self.key,capture)
        self.assertEqual(result["status"],"CALIBRATION_SAMPLE_READY")
        self.assertEqual(base64.b64decode(result["image_b64"]),frame)
        self.assertFalse(result["fresh_frame_verified"])
        self.assertFalse(result["monitoring_enabled"])
        self.assertEqual(capture.call_count,1)
    def test_reject_invalid_image(self):
        result=calibration_sample(self.data,self.key,Mock(return_value=b"not jpeg"))
        self.assertEqual(result["status"],"FRAME_DECODE_FAILED")
        self.assertNotIn("image_b64",result)
    def test_invalid_envelope(self):
        capture=Mock()
        with self.assertRaises(ValueError):
            calibration_sample(dict(self.data,envelope="invalid"),self.key,capture)
        capture.assert_not_called()
    def test_no_image_on_capture_failure(self):
        result=calibration_sample(self.data,self.key,Mock(side_effect=ValueError("TARGET_OFFLINE")))
        self.assertEqual(result["status"],"TARGET_OFFLINE")
        self.assertNotIn("image_b64",result)
