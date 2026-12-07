import base64
import json
import time
import unittest
from unittest.mock import Mock, patch
import hashlib
import subprocess
import numpy as np
from panel_alignment import make_reference, WIDTH, HEIGHT
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
from calibration_capture import calibration_sample, enroll_alignment, diagnose, integrated_check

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

    def test_diagnostic_failure_is_visible(self):
        with patch("calibration_capture.decode_gray",side_effect=subprocess.TimeoutExpired("private",10)):
            d=diagnose(b"sample",None)
            self.assertEqual(d["reason"],"GRAY_DECODE_TIMEOUT")
            self.assertFalse(d["fresh_frame_verified"])
            self.assertIsNone(d["reading"])
    def test_compute_failure_is_sanitized(self):
        with patch("calibration_capture.decode_gray",return_value=b"sample"),patch("calibration_capture.inspect_gray",side_effect=RuntimeError("private test data")):
            d=diagnose(b"sample",None)
            self.assertEqual(d["reason"],"ALIGNMENT_COMPUTE_ERROR")
            self.assertNotIn("private test data",json.dumps(d))
    def test_existing_sample_verification(self):
        frame=b"\xff\xd8mock\xff\xd9"
        gray=np.random.default_rng(123).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()
        ref=make_reference(gray)
        with patch("calibration_capture.decode_gray",return_value=gray):
            r=enroll_alignment({"image_b64":base64.b64encode(frame).decode(),
                "fingerprint":hashlib.sha256(frame).hexdigest()[:16],"alignment_reference":ref})
        self.assertEqual(r["status"],"ALIGNMENT_SAMPLE_INSPECTED")
        self.assertEqual(r["diagnostics"]["alignment"]["status"],"ALIGNMENT_OK")
        self.assertFalse(r["monitoring_enabled"])
        self.assertNotIn("reference",r)

    def test_integrated_check_does_not_export_image(self):
        gray=np.random.default_rng(123).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()
        ref=make_reference(gray)
        with patch("calibration_capture.calibration_sample",return_value={
              "status":"CALIBRATION_SAMPLE_READY","monitoring_enabled":False,"fresh_frame_verified":False,
              "revision":1,"diagnostics":{"reading":None}}) as call:
            r=integrated_check(dict(self.data,alignment_reference=ref,previous_clock=None),self.key)
        self.assertEqual(r["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertFalse(call.call_args.kwargs["include_image"])
        self.assertNotIn("image_b64",r)
        self.assertFalse(r["monitoring_enabled"])
    def test_calibration_metadata_only(self):
        frame=b"\xff\xd8mock\xff\xd9"
        with patch("calibration_capture.diagnose",return_value={"status":"CALIBRATION_ONLY","clock_candidate":None}):
            r=calibration_sample(self.data,self.key,Mock(return_value=frame),include_image=False)
        self.assertEqual(r["status"],"CALIBRATION_SAMPLE_READY")
        self.assertNotIn("image_b64",r)
        self.assertFalse(r["freshness"]["verified"])
        self.assertFalse(r["session"]["renewal_performed"])


    def test_integrated_snapshot_opt_in_preserves_single_capture(self):
        gray=np.random.default_rng(123).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()
        ref=make_reference(gray)
        with patch("calibration_capture.calibration_sample",return_value={
              "status":"CALIBRATION_SAMPLE_READY","monitoring_enabled":False,"fresh_frame_verified":False,
              "revision":1,"image_b64":"test-fixture","diagnostics":{"reading":None}}) as call:
            r=integrated_check(dict(self.data,alignment_reference=ref,previous_clock=None,include_snapshot=True),self.key)
        self.assertEqual(r["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertTrue(call.call_args.kwargs["include_image"])
        self.assertNotIn("include_snapshot",call.call_args.args[0])
        self.assertEqual(r["image_b64"],"test-fixture")
        self.assertFalse(r["monitoring_enabled"])
        self.assertEqual(call.call_count,1)

    def test_integrated_snapshot_rejects_non_boolean(self):
        with self.assertRaises(ValueError):
            integrated_check(dict(self.data,alignment_reference="",previous_clock=None,include_snapshot="true"),self.key)
