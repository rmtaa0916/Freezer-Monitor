import unittest
from display_diagnostics import WIDTH,HEIGHT,CLOCK_X,GLYPHS,clock_candidate,inspect_gray
class DisplayDiagnosticsTests(unittest.TestCase):
    def clock(self,text):
        frame=bytearray(WIDTH*HEIGHT)
        for x,d in zip(CLOCK_X,text):
            for k,b in enumerate(GLYPHS[int(d)]):
                frame[(2+k//7)*WIDTH+x+k%7]=255 if b=="1" else 0
        return frame
    def test_clock_all_digits(self):
        self.assertEqual(clock_candidate(self.clock("20261207094538")),"2026-12-07T09:45:38+08:00")
    def test_invalid_clock(self):
        self.assertIsNone(clock_candidate(self.clock("20261307094538")))
    def test_blank_rejected(self):
        self.assertIsNone(clock_candidate(bytes(WIDTH*HEIGHT)))
    def test_never_returns_reading(self):
        r=inspect_gray(self.clock("20261208005123"))
        self.assertIsNone(r["reading"])
        self.assertFalse(r["fresh_frame_verified"])
        self.assertEqual(r["alignment"]["status"],"ALIGNMENT_REFERENCE_REQUIRED")
        self.assertNotIn("left",r)
    def test_wrong_dimensions(self):
        with self.assertRaises(ValueError):
            inspect_gray(b"small")
