import json
import os
import unittest
import subprocess
from types import SimpleNamespace
from unittest.mock import patch,Mock
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
from live_frame_check import trusted_hls,extract_frame,extract_jpeg,check_frame,capture,CAPTURE_LOCK,TARGET_MODEL,TARGET_NAME,FrameDecodeError,decoder_reason

URL="https://example.livestreaming.io.mi.com/test.m3u8"
class FrameCheckTests(unittest.TestCase):
    def setUp(self):
        self.key=os.urandom(32)
        self.payload={"region":"sg","device_id":"synthetic","redirect":"synthetic","access_token":"dummy","refresh_token":"dummy","obtained_at":1000,"expires_in":100}
        self.data={"revision":1,"envelope":seal(json.dumps(self.payload).encode(),self.key,SESSION_SCOPE,1),"expected_device_id":"123"}
    def test_provider_url(self):
        self.assertEqual(trusted_hls({"code":0,"out":[URL]}),URL)
        for url in ("http://example.livestreaming.io.mi.com/test.m3u8","https://livestreaming.io.mi.com.evil.test/test.m3u8","https://x@livestreaming.io.mi.com/test.m3u8"):
            with self.assertRaises(ValueError): trusted_hls({"code":0,"out":[url]})
        with self.assertRaises(ValueError): trusted_hls({"code":1,"out":[URL]})
    def test_decode(self):
        run=Mock(return_value=SimpleNamespace(returncode=0,stdout=b"\xff\xd8test\xff\xd9"))
        r=extract_frame(URL,run)
        self.assertEqual(r["jpeg_bytes"],8)
        self.assertEqual(len(r["fingerprint"]),16)
        self.assertEqual(run.call_args.kwargs["timeout"],30)
    def test_decode_failure(self):
        with self.assertRaises(ValueError):
            extract_frame(URL,Mock(return_value=SimpleNamespace(returncode=0,stdout=b"bad")))
    def test_result_sanitized(self):
        result=check_frame(self.data,self.key,lambda p,d:{"jpeg_bytes":123,"fingerprint":"a"*16},now=1001)
        self.assertEqual(result["status"],"JPEG_DECODED")
        self.assertFalse(result["fresh_frame_verified"])
        self.assertNotIn("dummy",json.dumps(result))
    def test_pin_required(self):
        with self.assertRaises(ValueError):
            check_frame(dict(self.data,expected_device_id="wrong"),self.key,now=1001)
    def test_wrong_camera(self):
        with patch("live_frame_check.CaptureSession"),patch("live_frame_check.CloudApi") as api,patch("live_frame_check.candidate_inventory",return_value=({"456":{"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}},{"456"})):
            with self.assertRaisesRegex(ValueError,"TARGET_IDENTITY_MISMATCH"):
                capture(self.payload,"123")
            api.return_value.call_action.assert_not_called()
    def test_concurrent(self):
        CAPTURE_LOCK.acquire()
        try:
            self.assertEqual(check_frame(self.data,self.key,now=1001)["status"],"CAPTURE_BUSY")
        finally:
            CAPTURE_LOCK.release()

    def test_calibration_preserves_detail(self):
        run=Mock(return_value=SimpleNamespace(returncode=0,stdout=b"\xff\xd8test\xff\xd9"))
        extract_jpeg(URL,run,calibration=True)
        args=run.call_args.args[0]
        self.assertEqual(args[args.index("-vf")+1],r"scale=min(iw\,1920):-2")
        self.assertEqual(args[args.index("-q:v")+1],"2")
        self.assertEqual(run.call_args.kwargs["timeout"],30)

    def test_multiple_jpegs_from_one_stream(self):
        from live_frame_check import extract_calibration_frames
        a=b"\xff\xd8a\xff\xd9"; b=b"\xff\xd8b\xff\xd9"
        run=Mock(return_value=SimpleNamespace(returncode=0,stdout=a+b))
        self.assertEqual(extract_calibration_frames(URL,run),(a,b))
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][run.call_args.args[0].index("-frames:v")+1],"3")
        with self.assertRaises(FrameDecodeError):
            extract_calibration_frames(URL,Mock(return_value=SimpleNamespace(returncode=0,stdout=a+b"bad")))

    def test_decoder_failure_classification(self):
        self.assertEqual(decoder_reason(b'HTTP error 403 Forbidden private synthetic URL'),"UPSTREAM_ACCESS_REJECTED")
        self.assertEqual(decoder_reason(b'HTTP error 404 Not Found'),"UPSTREAM_NOT_FOUND")
        self.assertEqual(decoder_reason(b'HTTP error 429 Too Many Requests'),"UPSTREAM_RATE_LIMIT")
        self.assertEqual(decoder_reason(b'private unrecognized text'),"FFMPEG_NONZERO_EXIT")
    def test_decoder_timeout(self):
        with self.assertRaises(FrameDecodeError) as err:
            extract_jpeg(URL,Mock(side_effect=subprocess.TimeoutExpired("private synthetic command",30)))
        self.assertEqual(err.exception.reason,"DECODER_TIMEOUT")
    def test_decoder_empty_output(self):
        with self.assertRaises(FrameDecodeError) as err:
            extract_jpeg(URL,Mock(return_value=SimpleNamespace(returncode=0,stdout=b"")))
        self.assertEqual(err.exception.reason,"EMPTY_FRAME")
    def test_safe_reason_reaches_caller(self):
        result=check_frame(self.data,self.key,Mock(side_effect=FrameDecodeError("UPSTREAM_ACCESS_REJECTED")),now=1001)
        self.assertEqual(result["status"],"FRAME_DECODE_FAILED")
        self.assertEqual(result["decoder_reason"],"UPSTREAM_ACCESS_REJECTED")
        self.assertFalse(result["fresh_frame_verified"])

    def test_decoder_404_stage_classification(self):
        from live_frame_check import decoder_404_stage
        self.assertEqual(decoder_404_stage(b"HTTP error 404 Not Found https://x.livestreaming.io.mi.com/a.m3u8?s=1"),"PLAYLIST")
        self.assertEqual(decoder_404_stage(b"Failed to reload playlist: HTTP error 404 Not Found https://x/b.m3u8"),"VARIANT_PLAYLIST")
        self.assertEqual(decoder_404_stage(b"HTTP error 404 Not Found https://x/seg01.ts?s=1"),"MEDIA_SEGMENT")
        self.assertEqual(decoder_404_stage(b"HTTP error 404 Not Found https://x/enc.key"),"ENCRYPTION_KEY")
        self.assertEqual(decoder_404_stage(b"HTTP error 404 Not Found"),"UNKNOWN")
        self.assertIsNone(decoder_404_stage(b"HTTP error 403 Forbidden"))

    def test_capture_cleanup_and_opt_in_pre_stop(self):
        inv=({"123":{"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}},{"123"})
        api=Mock()
        api.call_action.side_effect=[{"code":0,"out":[URL],"did":"123"},{"code":0,"out":[],"did":"123","siid":7,"aiid":2}]
        with patch("live_frame_check.CaptureSession"),patch("live_frame_check.CloudApi",return_value=api),patch("live_frame_check.candidate_inventory",return_value=inv),patch.dict(os.environ,{},clear=False):
            os.environ.pop("FREEZER_HLS_STOP_BEFORE_START",None)
            self.assertEqual(capture(self.payload,"123",decoder=lambda u:u),URL)
        self.assertEqual([(c.args[1],c.args[2],c.args[3]) for c in api.call_action.call_args_list],[(7,1,[2]),(7,2,[])])

        api2=Mock()
        api2.call_action.side_effect=[{"code":0,"out":[],"did":"123","siid":7,"aiid":2},{"code":0,"out":[URL],"did":"123"},{"code":0,"out":[],"did":"123","siid":7,"aiid":2}]
        with patch("live_frame_check.CaptureSession"),patch("live_frame_check.CloudApi",return_value=api2),patch("live_frame_check.candidate_inventory",return_value=inv),patch.dict(os.environ,{"FREEZER_HLS_STOP_BEFORE_START":"1"}):
            self.assertEqual(capture(self.payload,"123",decoder=lambda u:u),URL)
        self.assertEqual([(c.args[1],c.args[2],c.args[3]) for c in api2.call_action.call_args_list],[(7,2,[]),(7,1,[2]),(7,2,[])])

    def test_decoder_error_carries_cleanup_confirmation(self):
        from live_frame_check import FrameDecodeError
        inv=({"123":{"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}},{"123"})
        for a,b in (({"code":0,"out":[]},True),({"code":1},False),(OSError("mock stop failure"),False)):
            with self.subTest(confirmed=b):
                api=Mock()
                api.call_action.side_effect=[{"code":0,"out":[URL],"did":"123"},a]
                e=FrameDecodeError("UPSTREAM_NOT_FOUND")
                with patch("live_frame_check.CaptureSession"),patch("live_frame_check.CloudApi",return_value=api),patch("live_frame_check.candidate_inventory",return_value=inv),patch.dict(os.environ,{"FREEZER_HLS_STOP_BEFORE_START":"0"}):
                    with self.assertRaises(FrameDecodeError) as raised:
                        capture(self.payload,"123",decoder=Mock(side_effect=e))
                self.assertIs(raised.exception,e)
                self.assertIs(e.cleanup_confirmed,b)
                self.assertEqual(api.call_action.call_count,2)

    def test_trusted_hls_rejects_empty_userinfo_and_del(self):
        for bad in ("https://@livestreaming.io.mi.com/test.m3u8","https://livestreaming.io.mi.com/test.m3u8\x7f","https://livestreaming.io.mi.com/test.m3u8 "):
            with self.assertRaises(ValueError): trusted_hls({"code":0,"out":[bad]})
