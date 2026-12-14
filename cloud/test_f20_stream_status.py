"""F20 stream-status contract: synthetic evidence only; no camera or network."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h


def sample(**changes):
    return dict(did="123", siid=7, piid=9, code=0, value=1, **{}) | changes


class StreamStatusTests(unittest.TestCase):
    def test_status_values_and_envelope(self):
        for value, label in ((1, "AVAILABLE"), (2, "IN_USE"), (3, "UNAVAILABLE")):
            with self.subTest(value=value):
                row = sample(value=value)
                self.assertEqual(h._stream_status_value([row], "123"), label)
                self.assertEqual(h._stream_status_value({"code": 0, "result": [row]}, "123"), label)

    def test_reject_wrong_identity_or_property(self):
        for row in (sample(did="456"), sample(siid=8), sample(piid=8),
                    sample(siid=True), sample(value=True), sample(value="1"),
                    sample(value=99), sample(code=None)):
            with self.subTest(row=row):
                self.assertEqual(h._stream_status_value([row], "123"), "INVALID")

    def test_reject_errors_and_ambiguous_rows(self):
        self.assertEqual(h._stream_status_value([sample(code=-1)], "123"), "REJECTED")
        self.assertEqual(h._stream_status_value({"code": -1}, "123"), "REJECTED")
        for response in (None, [], [sample(), sample()], {"code": 0, "result": []}):
            self.assertEqual(h._stream_status_value(response, "123"), "INVALID")

    def test_query_is_pinned_read_only_once_after_stop(self):
        session = object.__new__(h.TransportSession)
        session.did = "123"
        session.identity_pinned = True
        session.stop_attempted = False
        session.status_read_attempted = False
        with patch.object(h.Session, "_request", return_value=[sample()]) as request:
            self.assertEqual(h._read_stream_status(session, "123"), "READ_FAILED")
            request.assert_not_called()
            session.stop_attempted = True
            self.assertEqual(h._read_stream_status(session, "456"), "READ_FAILED")
            request.assert_not_called()
            self.assertEqual(h._read_stream_status(session, "123"), "AVAILABLE")
            request.assert_called_once_with(
                session, "POST", h.STREAM_STATUS_PATH, retry_on_401=False,
                json_body={"datasource": 1, "params": [{"did": "123", "siid": 7, "piid": 9}]})
            self.assertEqual(h._read_stream_status(session, "123"), "READ_FAILED")
            self.assertEqual(request.call_count, 1)

    def test_status_only_admitted_on_final_attempt(self):
        calls = []
        def fail(payload, did, profile, result, **kwargs):
            calls.append(kwargs.get("post_failure_status", False))
            result.update(https_status=404, https_error=None, playlist_valid=False,
                          ffmpeg_status="UPSTREAM_NOT_FOUND", jpeg_valid=False,
                          jpeg_bytes=0, stream_cleanup_status="STOP_CONFIRMED")
        for flag, expected in (("1", [False, True]), ("0", [False, False])):
            calls.clear()
            with patch.dict(os.environ, {
                    "FREEZER_INTEGRATED_HLS_F17_REACQUIRE_404": "1",
                    "FREEZER_INTEGRATED_HLS_F18_COOLDOWN_EXPERIMENT": "0",
                    "FREEZER_INTEGRATED_HLS_F20_STATUS": flag}), \
                    patch.object(h, "_capture_and_compare", side_effect=fail), \
                    patch.object(h.time, "monotonic", return_value=0), \
                    patch.object(h.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(h.FrameDecodeError):
                    h.capture_for_integrated({}, "123")
            self.assertEqual(calls, expected)


if __name__ == "__main__":
    unittest.main()
