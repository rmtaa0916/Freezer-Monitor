"""F09 offline regression; synthetic JPEG/planes, no network or camera."""
import os,base64,hashlib,unittest
from unittest.mock import patch
import numpy as np
import panel_profile_f09 as f
import calibration_capture as c
import hls_transport_diagnostic as h
from live_frame_check import FrameDecodeError, CAPTURE_LOCK
from test_integrated_sampler_routing import IntegratedSamplerRoutingTests as Fixture

JPEG=b"\xff\xd8\xff\xc0\x00\x0b\x08\x01\x68\x02\x80\x01\x01\x11\x00\xff\xd9"

class F09ProfileTests(unittest.TestCase):
    def plane(self):
        return np.random.default_rng(109).integers(0,256,640*360,dtype=np.uint8).tobytes()
    def test_separate_reference_strict_geometry(self):
        gray=self.plane()
        ref=f.enroll(gray)
        self.assertTrue(ref.startswith("F09:"))
        self.assertEqual(len(f.reference_parts(ref)),3)
        a=f.locate(gray,ref)
        self.assertEqual(a["status"],"ALIGNMENT_OK")
        self.assertEqual((a["dx"],a["dy"],a["angle"]),(0.,0.,0.))
        self.assertEqual(a["profile"],"F09")
        self.assertEqual(len(f.crop(gray,f.LEFT,a)),99)
    def test_invalid_or_untextured_reference(self):
        for value in (None,"F09:bad","F09:"+base64.b64encode(bytes(f.TOTAL)).decode()):
            with self.assertRaises(ValueError):f.reference_parts(value)
        with self.assertRaises(ValueError):f.enroll(bytes(640*360))
    def test_independent_blank_frame_rejected(self):
        a=f.locate(bytes(640*360),f.enroll(self.plane()))
        self.assertEqual(a["status"],"ALIGNMENT_FAILED")
    def test_negative_sign_requires_horizontal_bar(self):
        x=np.full((11,7),80,dtype=np.uint8);x[4:6,2:5]=240
        self.assertTrue(f.negative_sign(x.tobytes()))
        x[:,3]=240
        self.assertFalse(f.negative_sign(x.tobytes()))
        self.assertFalse(f.negative_sign(bytes(77)))
        self.assertFalse(f.negative_sign(b"bad"))
    def test_sign_gate_and_no_accepted_reading(self):
        a=dict(status="ALIGNMENT_OK",profile="F09")
        q=dict(status="ADVISORY_CANDIDATE",candidate=80,validated=False)
        with patch.object(f,"locate",return_value=a),patch.object(f,"crop",return_value=bytes(77)),patch.object(f,"recognize_pair",return_value=q.copy()),patch.object(f,"clock_candidate",return_value=None):
            out=f.inspect(b"", "synthetic")
        self.assertEqual(out["recognition"]["status"],"DIGIT_PAIR_UNCERTAIN")
        self.assertIsNone(out["recognition"]["candidate"])
        self.assertIsNone(out["reading"])
        self.assertFalse(out["fresh_frame_verified"])
    def test_qualified_negative_is_still_advisory(self):
        x=np.full((11,7),80,dtype=np.uint8);x[4:6,2:5]=240
        with patch.object(f,"locate",return_value=dict(status="ALIGNMENT_OK",profile="F09")),patch.object(f,"crop",return_value=x.tobytes()),patch.object(f,"recognize_pair",return_value=dict(status="ADVISORY_CANDIDATE",candidate=80,validated=False)),patch.object(f,"clock_candidate",return_value=None):
            out=f.inspect(b"", "synthetic")
        self.assertEqual(out["recognition"]["candidate"],80)
        self.assertEqual(out["recognition"]["sign_candidate"],"NEGATIVE")
        self.assertFalse(out["recognition"]["validated"])
        self.assertIsNone(out["reading"])
    def test_enrollment_is_explicit_and_legacy_unchanged(self):
        data={"image_b64":base64.b64encode(JPEG).decode(),"fingerprint":hashlib.sha256(JPEG).hexdigest()[:16]}
        with patch.object(c,"decode_gray",return_value=self.plane()):
            old=c.enroll_alignment(data)
            new=c.enroll_alignment(dict(data,alignment_profile="F09"))
            with self.assertRaises(ValueError):c.enroll_alignment(dict(data,alignment_profile="wrong"))
        self.assertEqual(old["version"],1)
        self.assertEqual(new["version"],9)
        self.assertTrue(new["reference"].startswith("F09:"))
        self.assertFalse(new["monitoring_enabled"])

class F09IntegratedTests(unittest.TestCase):
    def capture(self,**change):
        calls=[]
        def impl(payload,did,profile,result,**kw):
            calls.append((profile,kw["readiness_retry"]))
            result.update(https_status=200,playlist_valid=True,ffmpeg_status="JPEG_DECODED",
                          jpeg_valid=True,jpeg_bytes=len(JPEG),stream_cleanup_status="STOP_CONFIRMED")
            result.update(change)
            kw["snapshot_sink"](JPEG)
        return calls,impl
    def test_exact_one_stream_adapter(self):
        calls,impl=self.capture()
        self.assertEqual(h.capture_for_integrated({},"123",capture_impl=impl),JPEG)
        self.assertEqual(calls,[(2,True)])
    def test_invalid_playlist_or_stop_never_returns_image(self):
        for change in (dict(https_status=404,playlist_valid=False),dict(stream_cleanup_status="STOP_FAILED"),
                       dict(jpeg_bytes=0),dict(ffmpeg_status="UPSTREAM_NOT_FOUND")):
            calls,impl=self.capture(**change)
            with self.assertRaises((FrameDecodeError,ValueError)):h.capture_for_integrated({},"123",capture_impl=impl)
            self.assertEqual(calls,[(2,True)])
    def test_opt_in_routes_under_existing_lock_no_legacy_retry(self):
        fix=Fixture();fix.setUp();calls=[]
        def once(payload,did):
            self.assertTrue(CAPTURE_LOCK.locked());calls.append(1);return JPEG
        with patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F09_ENABLED":"1"},clear=True),patch.object(h,"capture_for_integrated",side_effect=once),patch.object(c,"capture_with_404_retry",side_effect=AssertionError("legacy route")),patch.object(c,"diagnose",return_value={"status":"CALIBRATION_ONLY","clock_candidate":None}):
            r=c.integrated_check(dict(fix.data,include_snapshot=True),fix.key)
        self.assertEqual(r["status"],"INTEGRATED_CHECK_COMPLETE")
        self.assertEqual(r["capture_retry"]["attempts"],1)
        self.assertEqual(calls,[1])
        self.assertFalse(r["fresh_frame_verified"])
    def test_404_is_not_replayed_on_recurring_route(self):
        fix=Fixture();fix.setUp()
        with patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F09_ENABLED":"1"},clear=True),patch.object(h,"capture_for_integrated",side_effect=FrameDecodeError("UPSTREAM_NOT_FOUND")) as cap,patch.object(c,"capture_with_404_retry",side_effect=AssertionError("legacy retry")):
            r=c.integrated_check(fix.data,fix.key)
        self.assertEqual(r["status"],"FRAME_DECODE_FAILED")
        self.assertEqual(r["capture_retry"]["attempts"],1)
        self.assertEqual(cap.call_count,1)
        self.assertFalse(CAPTURE_LOCK.locked())

if __name__=="__main__":unittest.main()
