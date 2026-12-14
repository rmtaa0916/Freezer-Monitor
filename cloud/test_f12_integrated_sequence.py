"""F12 isolated sequence regression: no network, auth, camera or device actions."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

A=b"\xff\xd8first\xff\xd9"
B=b"\xff\xd8second\xff\xd9"
C=b"\xff\xd8third\xff\xd9"
URL="https://example.invalid/playlist.m3u8"

class SequenceTests(unittest.TestCase):
    def setUp(self):
        # F12 regression tests must exercise their own transport mode even when
        # the Render build environment enables the F15 production route.
        guard=patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F15_DIRECT_DECODER":"0"})
        guard.start()
        self.addCleanup(guard.stop)

    def invoke(self, frames, *, cleanup="STOP_CONFIRMED", status=200,
               mismatch=False, dimensions=True, repeat=False):
        calls=[]
        decodes=[]
        def decoder(url):
            decodes.append(url)
            return frames
        def impl(payload,did,profile,result,**kwargs):
            calls.append(profile)
            result.update(stream_cleanup_status=cleanup,https_status=status,
                          playlist_valid=status==200,
                          ffmpeg_status="UPSTREAM_NOT_FOUND" if status==404 else "JPEG_DECODED")
            if status!=200:
                return
            try:
                first=kwargs["decoder"](URL,calibration=True)
                if repeat:
                    kwargs["decoder"](URL,calibration=True)
            except h.FrameDecodeError as e:
                result.update(ffmpeg_status=e.reason,jpeg_valid=False)
                return
            first=B if mismatch else first
            kwargs["snapshot_sink"](first)
            result.update(jpeg_valid=True,jpeg_bytes=len(first))
        with patch.object(h,"jpeg_metadata",return_value={"calibrated_dimensions":dimensions}), contextlib.redirect_stdout(io.StringIO()):
            try:
                actual=h.capture_for_integrated({}, "123", capture_impl=impl,sequence_decoder=decoder)
            except (h.FrameDecodeError,ValueError) as e:
                actual=e
        self.assertEqual(calls,[2])
        self.assertEqual(decodes,[] if status!=200 else [URL])
        return actual

    def test_original_sequence_one_stream(self):
        for frames in ((A,), (A,B), (A,B,C)):
            self.assertEqual(self.invoke(frames),frames)

    def test_reject_invalid_sequences(self):
        for frames in ((),[A],(A,B,C,A),(A,b"bad"),(A,b"\xff\xd8"+b"x"*262145+b"\xff\xd9")):
            self.assertIsInstance(self.invoke(frames),h.FrameDecodeError)

    def test_reject_dimensions_mismatch_and_repeat(self):
        self.assertIsInstance(self.invoke((A,B),dimensions=False),h.FrameDecodeError)
        self.assertIsInstance(self.invoke((A,B),mismatch=True),h.FrameDecodeError)
        self.assertIsInstance(self.invoke((A,B),repeat=True),h.FrameDecodeError)

    def test_cleanup_and_invalid_playlist_fail_closed(self):
        self.assertIsInstance(self.invoke((A,B),cleanup="STOP_FAILED"),ValueError)
        failure=self.invoke((A,B),status=404)
        self.assertEqual(failure.reason,"UPSTREAM_NOT_FOUND")

    def test_default_returns_original_bytes(self):
        def impl(payload,did,profile,result,**kwargs):
            self.assertNotIn("decoder",kwargs)
            kwargs["snapshot_sink"](A)
            result.update(stream_cleanup_status="STOP_CONFIRMED",https_status=200,
                          playlist_valid=True,ffmpeg_status="JPEG_DECODED",
                          jpeg_valid=True,jpeg_bytes=len(A))
        with patch.object(h,"jpeg_metadata",return_value={"calibrated_dimensions":True}),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(h.capture_for_integrated({}, "123",capture_impl=impl),A)

if __name__=="__main__":
    unittest.main()
