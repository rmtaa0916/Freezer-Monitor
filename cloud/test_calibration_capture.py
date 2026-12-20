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
from calibration_capture import (calibration_sample, enroll_alignment, diagnose, integrated_check,
                                 integrated_check_from_home_assistant)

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


class IntegratedRetryTests(unittest.TestCase):
    def setUp(self):
        self.report={}
        self.decoder=Mock()
        self.pause=Mock()
        self.clock=Mock(return_value=0)
        self.payload={"private":"synthetic-only"}
        self.frame=b"\xff\xd8test\xff\xd9"

    def invoke(self,fn):
        from calibration_capture import capture_with_404_retry
        return capture_with_404_retry(self.payload,"123",self.decoder,self.report,
                                      capture_fn=fn,pause=self.pause,monotonic=self.clock)

    def test_first_success_no_extra_action(self):
        fn=Mock(return_value=self.frame)
        self.assertEqual(self.invoke(fn),self.frame)
        fn.assert_called_once_with(self.payload,"123",decoder=self.decoder)
        self.pause.assert_not_called()
        self.assertEqual(self.report,{"attempts":1,"status":"FIRST_ATTEMPT_SUCCEEDED"})

    def test_transient_404_fresh_capture_once(self):
        from live_frame_check import FrameDecodeError
        fn=Mock(side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),self.frame])
        self.assertEqual(self.invoke(fn),self.frame)
        self.assertEqual(fn.call_count,2)
        self.pause.assert_called_once_with(3)
        self.assertEqual(self.report,{"attempts":2,"status":"RETRY_SUCCEEDED"})

    def test_repeated_404_stops(self):
        from live_frame_check import FrameDecodeError
        fn=Mock(side_effect=FrameDecodeError("UPSTREAM_NOT_FOUND"))
        with self.assertRaises(FrameDecodeError): self.invoke(fn)
        self.assertEqual(fn.call_count,3)
        self.assertEqual(self.report,{"attempts":3,"status":"RETRY_FAILED"})
        self.assertEqual([x.args[0] for x in self.pause.call_args_list],[3,7])

    def test_third_attempt_recovers(self):
        from live_frame_check import FrameDecodeError
        fn=Mock(side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),FrameDecodeError("UPSTREAM_NOT_FOUND"),self.frame])
        self.assertEqual(self.invoke(fn),self.frame)
        self.assertEqual(fn.call_count,3)
        self.assertEqual(self.report,{"attempts":3,"status":"RETRY_SUCCEEDED"})
        self.assertEqual([x.args[0] for x in self.pause.call_args_list],[3,7])

    def test_other_errors_never_retried(self):
        from live_frame_check import FrameDecodeError
        for reason in ("UPSTREAM_ACCESS_REJECTED","UPSTREAM_RATE_LIMIT","DECODER_TIMEOUT","UPSTREAM_TIMEOUT","PROTOCOL_BLOCKED"):
            with self.subTest(reason=reason):
                self.report.clear()
                fn=Mock(side_effect=FrameDecodeError(reason))
                with self.assertRaises(FrameDecodeError): self.invoke(fn)
                self.assertEqual(fn.call_count,1)
                self.assertEqual(self.report,{"attempts":1,"status":"FIRST_ATTEMPT_FAILED"})
        self.pause.assert_not_called()

    def test_identity_and_unknown_failures_never_retried(self):
        for exc in (ValueError("TARGET_IDENTITY_MISMATCH"),RuntimeError("synthetic")):
            fn=Mock(side_effect=exc)
            with self.assertRaises(type(exc)): self.invoke(fn)
            self.assertEqual(fn.call_count,1)
        self.pause.assert_not_called()

    def test_budget_prevents_second_capture(self):
        from live_frame_check import FrameDecodeError
        self.clock.side_effect=[0,19]
        fn=Mock(side_effect=FrameDecodeError("UPSTREAM_NOT_FOUND"))
        with self.assertRaises(FrameDecodeError): self.invoke(fn)
        self.assertEqual(fn.call_count,1)
        self.pause.assert_not_called()
        self.assertEqual(self.report,{"attempts":1,"status":"RETRY_BUDGET_EXHAUSTED"})

    def test_budget_rechecked_after_wait(self):
        from live_frame_check import FrameDecodeError
        self.clock.side_effect=[0,2,21]
        fn=Mock(side_effect=FrameDecodeError("UPSTREAM_NOT_FOUND"))
        with self.assertRaises(FrameDecodeError): self.invoke(fn)
        self.assertEqual(fn.call_count,1)
        self.pause.assert_called_once_with(3)

    def test_second_error_not_masked(self):
        from live_frame_check import FrameDecodeError
        fn=Mock(side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),FrameDecodeError("UPSTREAM_RATE_LIMIT")])
        with self.assertRaises(FrameDecodeError) as err: self.invoke(fn)
        self.assertEqual(err.exception.reason,"UPSTREAM_RATE_LIMIT")
        self.assertEqual(fn.call_count,2)

    def test_integrated_retry_within_capture_lock(self):
        from live_frame_check import FrameDecodeError, CAPTURE_LOCK
        key=b"k"*32
        data={"revision":1,"expected_device_id":"123",
              "envelope":seal(json.dumps({"region":"sg","obtained_at":int(time.time()),"expires_in":3600}).encode(),key,SESSION_SCOPE,1)}
        gray=np.random.default_rng(123).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()
        data.update(alignment_reference=make_reference(gray),previous_clock=None)
        attempts=[]
        def probe(*args,**kwargs):
            self.assertTrue(CAPTURE_LOCK.locked())
            attempts.append(1)
            if len(attempts)==1: raise FrameDecodeError("UPSTREAM_NOT_FOUND")
            return self.frame
        with patch("calibration_capture.capture",side_effect=probe),patch("calibration_capture.time.sleep"),patch("calibration_capture.diagnose",return_value={"status":"CALIBRATION_ONLY","clock_candidate":None}):
            r=integrated_check(data,key)
        self.assertEqual(r["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertEqual(r["capture_retry"],{"attempts":2,"status":"RETRY_SUCCEEDED"})
        self.assertNotIn("image_b64",r)
        self.assertEqual(len(attempts),2)
        self.assertFalse(CAPTURE_LOCK.locked())


class FrameSelectionTests(unittest.TestCase):
    def setUp(self):
        self.a=b"\xff\xd8a\xff\xd9"
        self.b=b"\xff\xd8b\xff\xd9"
        self.c=b"\xff\xd8c\xff\xd9"
        self.fresh={"status":"CLOCK_AGE_CANDIDATE_OK","verified":False}

    def diagnostic(self,value,clock="2026-12-08T08:00:00+08:00"):
        return {"clock_candidate":clock,"alignment":{"status":"ALIGNMENT_OK"},
                "recognition":{"status":"ADVISORY_CANDIDATE" if value is not None else "DIGIT_PAIR_UNCERTAIN",
                               "candidate":value,"validated":False}}

    def choose(self,frames,diagnostics,fresh=None):
        from calibration_capture import select_frame
        with patch("calibration_capture.diagnose",side_effect=diagnostics),patch("calibration_capture.freshness_candidate",side_effect=fresh or [self.fresh]*len(diagnostics)):
            return select_frame(frames,None,0,1,None)

    def test_uncertain_first_frame_recovers_from_second(self):
        frame,d,f=self.choose((self.a,self.b),(self.diagnostic(None),self.diagnostic(82)))
        self.assertEqual(frame,self.b)
        self.assertEqual(d["recognition"]["candidate"],82)

    def test_conflicting_candidates_never_accepted(self):
        frame,d,f=self.choose((self.a,self.b),(self.diagnostic(80),self.diagnostic(82)))
        self.assertEqual(d["recognition"]["status"],"DIGIT_PAIR_UNCERTAIN")
        self.assertIsNone(d["recognition"]["candidate"])
        self.assertTrue(d["frame_selection"]["conflict"])

    def test_identical_frames_do_not_count_twice(self):
        frame,d,f=self.choose((self.a,self.a),(self.diagnostic(82),))
        self.assertEqual(d["frame_selection"]["distinct_frames"],1)

    def test_stale_candidate_cannot_override_fresh_uncertain(self):
        frame,d,f=self.choose((self.a,self.b),(self.diagnostic(82),self.diagnostic(None)),
                              [{"status":"CLOCK_STALE","verified":False},self.fresh])
        self.assertEqual(frame,self.b)
        self.assertIsNone(d["recognition"]["candidate"])

    def test_agreement_selects_latest(self):
        frame,d,f=self.choose((self.a,self.b),(self.diagnostic(82),self.diagnostic(82,"2026-12-08T08:00:01+08:00")))
        self.assertEqual(frame,self.b)
        self.assertEqual(d["frame_selection"]["qualified_frames"],2)


class IntegratedSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.key=b"k"*32
        self.frame=b"\xff\xd8snapshot\xff\xd9"
        gray=np.random.default_rng(123).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()
        self.data={"revision":1,"expected_device_id":"123",
                   "envelope":seal(json.dumps({"region":"sg","obtained_at":int(time.time()),"expires_in":3600}).encode(),self.key,SESSION_SCOPE,1),
                   "alignment_reference":make_reference(gray),"previous_clock":None}
    def test_opt_in_same_frame(self):
        with patch("calibration_capture.capture",return_value=self.frame) as fn,patch("calibration_capture.diagnose",return_value={"status":"CALIBRATION_ONLY","clock_candidate":None}):
            result=integrated_check(dict(self.data,include_snapshot=True),self.key)
        self.assertEqual(result["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertEqual(base64.b64decode(result["image_b64"]),self.frame)
        self.assertEqual(result["fingerprint"],hashlib.sha256(self.frame).hexdigest()[:16])
        fn.assert_called_once()
    def test_snapshot_flag_strict(self):
        with patch("calibration_capture.capture") as fn:
            with self.assertRaises(ValueError):
                integrated_check(dict(self.data,include_snapshot="true"),self.key)
        fn.assert_not_called()
    def test_retry_snapshot_is_second_frame(self):
        from live_frame_check import FrameDecodeError
        with patch("calibration_capture.capture",side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),self.frame]) as fn,patch("calibration_capture.time.sleep"),patch("calibration_capture.diagnose",return_value={"status":"CALIBRATION_ONLY","clock_candidate":None}):
            result=integrated_check(dict(self.data,include_snapshot=True),self.key)
        self.assertEqual(base64.b64decode(result["image_b64"]),self.frame)
        self.assertEqual(result["capture_retry"]["status"],"RETRY_SUCCEEDED")
        self.assertEqual(fn.call_count,2)


class HomeAssistantIntegratedCheckTests(unittest.TestCase):
    def setUp(self):
        self.data={"revision":1,"expected_device_id":"123","envelope":"synthetic",
                   "alignment_reference":"F09:fixture","previous_clock":None}
        self.frame={"captured_at":1000,"jpeg":b"\xff\xd8ha-frame\xff\xd9","fingerprint":"a"*16}
        self.cache=Mock()
        self.cache.latest.return_value=self.frame

    def test_integrated_check_uses_cached_ha_frame_without_hls(self):
        diag={"alignment":{"status":"ALIGNMENT_OK"},
              "recognition":{"status":"ADVISORY_CANDIDATE","candidate":42,"validated":False},
              "clock_candidate":"2026-12-20T12:00:00+08:00"}
        with patch("calibration_capture.reference_parts"), \
             patch("calibration_capture.session_readiness",side_effect=AssertionError("HA source must not require legacy Xiaomi renewal")) as legacy_session, \
             patch("calibration_capture.diagnose",return_value=diag), \
             patch("calibration_capture.freshness_candidate",return_value={"status":"CLOCK_AGE_CANDIDATE_OK","verified":False}) as fresh, \
             patch("reflection_shadow.observe") as reflect, \
             patch("calibration_capture.capture") as hls_capture:
            result=integrated_check_from_home_assistant(self.data,b"key",self.cache,now=1010)
        self.assertEqual(result["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertEqual(result["purpose"],"advisory_only")
        self.assertEqual(result["capture_source"],"HOME_ASSISTANT")
        self.assertFalse(result["monitoring_enabled"])
        self.assertFalse(result["fresh_frame_verified"])
        self.assertEqual(result["fingerprint"],self.frame["fingerprint"])
        fresh.assert_called_once_with(diag["clock_candidate"],1000,1010,None)
        reflect.assert_not_called()
        hls_capture.assert_not_called()
        legacy_session.assert_not_called()

    def test_reflection_shadow_runs_on_fresh_uncertain_ha_frame(self):
        diag={"alignment":{"status":"ALIGNMENT_UNAVAILABLE"},
              "recognition":{"status":"DIGIT_PAIR_UNCERTAIN","candidate":None},
              "clock_candidate":"2026-12-20T12:00:00+08:00"}
        with patch("calibration_capture.reference_parts"), \
             patch("calibration_capture.diagnose",return_value=diag), \
             patch("calibration_capture.freshness_candidate",return_value={"status":"CLOCK_AGE_CANDIDATE_OK","verified":False}), \
             patch("reflection_shadow.observe") as reflect:
            result=integrated_check_from_home_assistant(self.data,b"key",self.cache,now=1010)
        self.assertEqual(result["capture_source"],"HOME_ASSISTANT")
        reflect.assert_called_once_with(self.frame["jpeg"])

    def test_missing_ha_frame_fails_without_hls_fallback(self):
        self.cache.latest.return_value=None
        with patch("calibration_capture.reference_parts"), \
             patch("calibration_capture.session_readiness",side_effect=AssertionError("HA source must not require legacy Xiaomi renewal")), \
             patch("calibration_capture.capture") as hls_capture:
            result=integrated_check_from_home_assistant(self.data,b"key",self.cache,now=1010)
        self.assertEqual(result["status"],"CAPTURE_FAILED")
        self.assertEqual(result["failure_reason"],"HA_FRAME_UNAVAILABLE")
        hls_capture.assert_not_called()
