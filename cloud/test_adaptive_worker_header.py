import unittest
from adaptive_worker import validate_frame_header
def jpg(w,h):
    return b'\xff\xd8\xff\xc0\x00\x08\x08'+h.to_bytes(2,'big')+w.to_bytes(2,'big')+b'\x01\xff\xd9'
class Tests(unittest.TestCase):
    def test_expected_header(self):validate_frame_header(jpg(640,360))
    def test_oversized_and_invalid(self):
        for raw in (jpg(16000,16000),jpg(1280,720),b'\xff\xd8\xff\xd9',b'bad'):
            with self.assertRaises(ValueError):validate_frame_header(raw)
