"""F21: preserve primary acquisition; switch only the existing bounded retry."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

FRAME = b"\xff\xd8frame\xff\xd9"
FAIL = dict(https_status=404, https_error=None, playlist_valid=False,
            ffmpeg_status="UPSTREAM_NOT_FOUND", jpeg_valid=False, jpeg_bytes=0,
            stream_cleanup_status="STOP_CONFIRMED")


class DirectFallbackTests(unittest.TestCase):
    def invoke(self, outcomes, enabled=True, with_sequence=True):
        modes = []
        def capture(payload, did, profile, result, **kwargs):
            self.assertEqual((did, profile), ("123", 2))
            direct = kwargs.get("decoder_first", False)
            outcome = outcomes[len(modes)]
            modes.append(direct)
            if outcome == "ok":
                jpeg = kwargs["decoder"]("https://example.invalid/p.m3u8", calibration=True) if with_sequence else FRAME
                result.update(https_status=None if direct else 200,
                              transport_mode="DIRECT_DECODER" if direct else "PLAYLIST_PROBE",
                              playlist_valid=not direct, ffmpeg_status="JPEG_DECODED",
                              jpeg_valid=True, jpeg_bytes=len(jpeg),
                              stream_cleanup_status="STOP_CONFIRMED")
                kwargs["snapshot_sink"](jpeg)
            else:
                result.update(outcome)
                if direct:
                    result.update(https_status=None, transport_mode="DIRECT_DECODER")
        cfg = {"FREEZER_INTEGRATED_HLS_F17_REACQUIRE_404": "1",
               "FREEZER_INTEGRATED_HLS_F15_DIRECT_DECODER": "0",
               "FREEZER_INTEGRATED_HLS_F18_COOLDOWN_EXPERIMENT": "0",
               "FREEZER_INTEGRATED_HLS_F21_DIRECT_FALLBACK": "1" if enabled else "0"}
        decoder = (lambda url: (FRAME,)) if with_sequence else None
        with patch.dict(os.environ, cfg), patch.object(h.time, "monotonic", return_value=0), \
                patch.object(h.time, "sleep"), \
                patch.object(h, "jpeg_metadata", return_value={"calibrated_dimensions": True}), \
                contextlib.redirect_stdout(io.StringIO()):
            try:
                result = h.capture_for_integrated({}, "123", capture_impl=capture, sequence_decoder=decoder)
            except (h.FrameDecodeError, ValueError) as exc:
                result = exc
        return result, modes

    def test_primary_success_unchanged(self):
        self.assertEqual(self.invoke(["ok"]), ((FRAME,), [False]))

    def test_confirmed_404_recovers_via_direct_decoder(self):
        self.assertEqual(self.invoke([FAIL, "ok"]), ((FRAME,), [False, True]))

    def test_direct_failure_does_not_open_third_stream(self):
        result, modes = self.invoke([FAIL, FAIL])
        self.assertEqual(result.reason, "UPSTREAM_NOT_FOUND")
        self.assertEqual(modes, [False, True])

    def test_unconfirmed_cleanup_does_not_retry(self):
        result, modes = self.invoke([dict(FAIL, stream_cleanup_status="STOP_FAILED")])
        self.assertIsInstance(result, ValueError)
        self.assertEqual(modes, [False])

    def test_disabled_preserves_legacy_retry(self):
        self.assertEqual(self.invoke([FAIL, "ok"], enabled=False), ((FRAME,), [False, False]))

    def test_no_sequence_preserves_legacy_retry(self):
        self.assertEqual(self.invoke([FAIL, "ok"], with_sequence=False), (FRAME, [False, False]))


if __name__ == "__main__":
    unittest.main()
