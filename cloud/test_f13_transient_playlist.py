"""F13 network-free transient playlist regression."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

URL="https://example.invalid/playlist.m3u8"
JPEG=b"\xff\xd8frame\xff\xd9"

def response(status=None,error=None,valid=False):
    return dict(https_status=status,https_error=error,playlist_valid=valid)

class TransientTests(unittest.TestCase):
    def compare(self, replies, *, enabled=True):
        reads=[]; decodes=[]; clock=[0.0]
        def get(url, **kwargs):
            self.assertEqual(url,URL)
            reads.append(url)
            return replies[min(len(reads)-1,len(replies)-1)]
        def sleep(seconds): clock[0]+=seconds
        def decode(url,**kwargs):
            decodes.append(url)
            return JPEG
        result={}
        h._compare_same_url(URL,2,result,monotonic=lambda:clock[0],
                            direct_get=get,decoder=decode,sleeper=sleep,
                            readiness_retry=True,transient_retry=enabled)
        self.assertEqual(decodes,[URL])
        self.assertEqual(result["playlist_readiness_attempts"],len(reads))
        self.assertLessEqual(clock[0],12)
        return result

    def test_transient_recovery(self):
        for failure in (response(error="TIMEOUT"),response(error="NETWORK_ERROR"),
                        response(502),response(503),response(504)):
            with self.subTest(failure=failure):
                result=self.compare([failure,response(200,valid=True)])
                self.assertTrue(result["playlist_valid"])
                self.assertEqual(result["playlist_readiness_attempts"],2)

    def test_three_attempt_limit(self):
        result=self.compare([response(error="NETWORK_ERROR")])
        self.assertEqual(result["playlist_readiness_attempts"],3)
        self.assertFalse(result["playlist_valid"])

    def test_terminal_cases_never_retry(self):
        for failure in (response(401),response(403),response(429),response(200),
                        response(301),response(error="TLS_ERROR"),
                        response(error="HTTP_PROTOCOL_ERROR")):
            self.assertEqual(self.compare([failure])["playlist_readiness_attempts"],1)

    def test_default_unchanged(self):
        self.assertEqual(self.compare([response(error="NETWORK_ERROR")],enabled=False)
                         ["playlist_readiness_attempts"],1)
        self.assertEqual(self.compare([response(404),response(200,valid=True)],enabled=False)
                         ["playlist_readiness_attempts"],2)

    def test_failure_labels(self):
        for failure,label in [(response(404),"UPSTREAM_NOT_FOUND"),
            (response(403),"UPSTREAM_ACCESS_REJECTED"),
            (response(429),"UPSTREAM_RATE_LIMIT"),
            (response(503),"UPSTREAM_UNAVAILABLE"),
            (response(error="TIMEOUT"),"UPSTREAM_TIMEOUT"),
            (response(error="NETWORK_ERROR"),"UPSTREAM_CONNECTION_FAILED"),
            (response(error="TLS_ERROR"),"STREAM_FORMAT_INVALID"),
            (response(200),"STREAM_FORMAT_INVALID")]:
            self.assertEqual(h.integrated_playlist_failure(failure,True),label)
        self.assertEqual(h.integrated_playlist_failure(response(503)),"STREAM_FORMAT_INVALID")

    def test_single_adapter_and_flag(self):
        calls=[]
        def impl(payload,did,profile,result,**kwargs):
            calls.append((profile,kwargs.get("transient_retry")))
            result.update(response(error="NETWORK_ERROR"),
                          stream_cleanup_status="STOP_CONFIRMED",
                          ffmpeg_status="UPSTREAM_CONNECTION_FAILED")
        with patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F13_TRANSIENT_RETRY":"1"}),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(h.FrameDecodeError) as error:
                h.capture_for_integrated({},"123",capture_impl=impl)
        self.assertEqual(error.exception.reason,"UPSTREAM_CONNECTION_FAILED")
        self.assertEqual(calls,[(2,True)])

if __name__=="__main__":
    unittest.main()
