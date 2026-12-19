import unittest
import isolated_rtsp_trial as t
from live_frame_check import FrameDecodeError

class RtspTrialTests(unittest.TestCase):
    def test_bound_uri_is_tls_and_keeps_address(self):
        host,url=t.bound_secure_link({"code":0,"out":["rtsp://video.io.mi.com:443/live?q=x"]},"1")
        self.assertEqual(host,"video.io.mi.com")
        self.assertEqual(url,"rtsps://video.io.mi.com:443/live?q=x")
    def test_invalid_address_and_multiplicity_rejected(self):
        for out in (["rtsp://example.org:443/live"],["rtsp://video.io.mi.com/live"],["rtsp://video.io.mi.com:443/live#fragment"],["rtsp://video.io.mi.com:443/a","rtsp://video.io.mi.com:443/b"]):
            with self.assertRaises(FrameDecodeError):t.bound_secure_link({"code":0,"out":out},"1")
    def test_window_is_one_shot(self):
        older=t._claimed
        try:
            t._claimed=False
            self.assertFalse(t.claim(t.START-1))
            self.assertTrue(t.claim(t.START))
            self.assertFalse(t.claim(t.START))
            self.assertFalse(t.claim(t.END))
        finally:t._claimed=older
