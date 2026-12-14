"""F22 historical transport tests: no network, camera, or credentials."""
import contextlib
import io
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

FRAME = b"\xff\xd8frame\xff\xd9"
FAIL = dict(transport_mode="DIRECT_DECODER", https_status=None, https_error=None,
            playlist_valid=False, ffmpeg_status="UPSTREAM_NOT_FOUND",
            jpeg_valid=False, jpeg_bytes=0, stream_cleanup_status="STOP_CONFIRMED")


class HistoricalTests(unittest.TestCase):
    def invoke(self, outcomes, elapsed=0, oversleep=0):
        calls, sleeps, report, clock = [], [], {}, [0]
        def capture(payload, did, profile, result, **kwargs):
            self.assertEqual((did, profile), ("123", 2))
            self.assertIs(kwargs["decoder_first"], True)
            outcome = outcomes[len(calls)]
            calls.append(profile)
            clock[0] += elapsed if len(calls) == 1 else 0
            if outcome == "ok":
                jpeg = kwargs["decoder"]("https://example.invalid/p.m3u8", calibration=True)
                result.update(transport_mode="DIRECT_DECODER", https_status=None,
                              playlist_valid=False, ffmpeg_status="JPEG_DECODED",
                              jpeg_valid=True, jpeg_bytes=len(jpeg),
                              stream_cleanup_status="STOP_CONFIRMED")
                kwargs["snapshot_sink"](jpeg)
            else:
                result.update(outcome)
        def sleep(seconds):
            sleeps.append(seconds)
            clock[0] += seconds + oversleep
        with patch.object(h, "jpeg_metadata", return_value={"calibrated_dimensions": True}), contextlib.redirect_stdout(io.StringIO()):
            try:
                result = h.capture_historical_for_integrated(
                    {}, "123", sequence_decoder=lambda url: (FRAME,), report=report,
                    capture_impl=capture, pause=sleep, monotonic=lambda: clock[0])
            except (h.FrameDecodeError, ValueError) as exc:
                result = exc
        return result, calls, sleeps, report

    def test_first_attempt(self):
        self.assertEqual(self.invoke(["ok"]), ((FRAME,), [2], [], {"attempts": 1, "status": "FIRST_ATTEMPT_SUCCEEDED"}))

    def test_second_attempt(self):
        self.assertEqual(self.invoke([FAIL, "ok"]), ((FRAME,), [2, 2], [3], {"attempts": 2, "status": "RETRY_SUCCEEDED"}))

    def test_third_attempt(self):
        self.assertEqual(self.invoke([FAIL, FAIL, "ok"]), ((FRAME,), [2, 2, 2], [3, 7], {"attempts": 3, "status": "RETRY_SUCCEEDED"}))

    def test_no_fourth_attempt(self):
        result, calls, sleeps, report = self.invoke([FAIL, FAIL, FAIL])
        self.assertEqual(result.reason, "UPSTREAM_NOT_FOUND")
        self.assertEqual((calls, sleeps, report["attempts"]), ([2, 2, 2], [3, 7], 3))

    def test_no_retry_after_other_or_ambiguous_failure(self):
        for change in ({"stream_cleanup_status": "STOP_FAILED"},
                       {"stream_cleanup_status": "STOP_REJECTED"},
                       {"ffmpeg_status": "UPSTREAM_ACCESS_REJECTED"},
                       {"ffmpeg_status": "UPSTREAM_RATE_LIMIT"},
                       {"ffmpeg_status": "UPSTREAM_TIMEOUT"},
                       {"jpeg_valid": True}, {"jpeg_bytes": 12},
                       {"https_status": 404}, {"https_error": "TLS_ERROR"}):
            with self.subTest(change=change):
                result, calls, sleeps, report = self.invoke([dict(FAIL, **change)])
                self.assertIsInstance(result, ValueError)
                self.assertEqual((calls, sleeps), ([2], []))

    def test_budget_before_delay(self):
        result, calls, sleeps, report = self.invoke([FAIL], elapsed=17)
        self.assertEqual((calls, sleeps, report["status"]), ([2], [], "RETRY_BUDGET_EXHAUSTED"))

    def test_budget_before_third_attempt(self):
        result, calls, sleeps, report = self.invoke([FAIL, FAIL], elapsed=10)
        self.assertEqual((calls, sleeps, report["status"]), ([2, 2], [3], "RETRY_BUDGET_EXHAUSTED"))

    def test_budget_after_delay(self):
        result, calls, sleeps, report = self.invoke([FAIL], elapsed=15, oversleep=2)
        self.assertEqual((calls, sleeps, report["status"]), ([2], [3], "RETRY_BUDGET_EXHAUSTED"))


if __name__ == "__main__":
    unittest.main()
