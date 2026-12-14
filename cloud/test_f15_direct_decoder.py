"""F15 direct decoder contract. All inputs are synthetic, no camera or network."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

URL="https://example.invalid/playlist.m3u8"
A=b"\xff\xd8first\xff\xd9"
B=b"\xff\xd8second\xff\xd9"

class DirectDecoder(unittest.TestCase):
    def test_decoder_once_without_independent_probe(self):
        calls=[]
        def get(*a,**kw):
            self.fail("independent GET forbidden in direct mode")
        def decode(url,*,calibration):
            self.assertEqual(url,URL)
            self.assertTrue(calibration)
            calls.append(url)
            return A
        r={}
        h._compare_same_url(URL,2,r,direct_get=get,decoder=decode,
                            readiness_retry=True,late_readiness=True,decoder_first=True)
        self.assertEqual(calls,[URL])
        self.assertIsNone(r["https_status"])
        self.assertFalse(r["playlist_valid"])
        self.assertEqual(r["transport_mode"],"DIRECT_DECODER")
        self.assertEqual(r["ffmpeg_status"],"JPEG_DECODED")
        self.assertFalse(r["fresh_frame_verified"])

    def invoke(self, frames, *, enabled=True, cleanup="STOP_CONFIRMED", mode="DIRECT_DECODER"):
        calls=[]
        def sequence(url):
            self.assertEqual(url,URL)
            if isinstance(frames,Exception):
                raise frames
            return frames
        def impl(payload,did,profile,r,**kwargs):
            calls.append(profile)
            self.assertEqual(kwargs.get("decoder_first",False),enabled)
            try:
                a=kwargs["decoder"](URL,calibration=True)
            except h.FrameDecodeError as e:
                r.update(ffmpeg_status=e.reason,jpeg_valid=False,jpeg_bytes=0)
            else:
                kwargs["snapshot_sink"](a)
                r.update(ffmpeg_status="JPEG_DECODED",jpeg_valid=True,jpeg_bytes=len(a))
            r.update(stream_cleanup_status=cleanup,transport_mode=mode,
                     https_status=None,playlist_valid=False)
        with patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F15_DIRECT_DECODER":"1" if enabled else "0"}),patch.object(h,"jpeg_metadata",return_value={"calibrated_dimensions":True}),contextlib.redirect_stdout(io.StringIO()):
            try:
                r=h.capture_for_integrated({},"123",capture_impl=impl,sequence_decoder=sequence)
            except (h.FrameDecodeError,ValueError) as e:
                r=e
        self.assertEqual(calls,[2])
        return r

    def test_original_frames_and_fail_closed(self):
        self.assertEqual(self.invoke((A,B)),(A,B))
        self.assertIsInstance(self.invoke((A,B),cleanup="STOP_FAILED"),ValueError)
        self.assertIsInstance(self.invoke((A,B),mode="PLAYLIST_PROBE"),h.FrameDecodeError)
        self.assertIsInstance(self.invoke((A,B),enabled=False),h.FrameDecodeError)
        self.assertIsInstance(self.invoke((A,b"bad")),h.FrameDecodeError)
        err=self.invoke(h.FrameDecodeError("UPSTREAM_NOT_FOUND"))
        self.assertEqual(err.reason,"UPSTREAM_NOT_FOUND")

if __name__=="__main__":
    unittest.main()
