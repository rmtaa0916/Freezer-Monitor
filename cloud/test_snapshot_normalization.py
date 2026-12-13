import hashlib
import struct
import unittest
from unittest.mock import patch
import zlib

import cv2
import numpy as np
import snapshot_normalization as m

def png(image):
    ok, data = cv2.imencode(".png", image)
    assert ok
    return data.tobytes()

class NormalizationTests(unittest.TestCase):
    def setUp(self):
        self.raw = png(np.random.default_rng(90).integers(0, 256, (600, 1024, 3), dtype=np.uint8))

    def test_conversion_and_hashes(self):
        # A successful conversion fixture must be compressible within the production cap.
        # Full-entropy random RGB is deliberately not assumed to fit at quality >= 90.
        image = np.full((600, 1024, 3), 28, dtype=np.uint8)
        cv2.rectangle(image, (140, 160), (880, 430), (80, 80, 80), -1)
        cv2.putText(image, "-80.0", (200, 350), cv2.FONT_HERSHEY_SIMPLEX,
                    4, (30, 220, 240), 8, cv2.LINE_AA)
        raw = png(image)
        result = m.normalize_png(raw, expected_dimensions=(1024, 600),
                                 expected_sha256=hashlib.sha256(raw).hexdigest())
        self.assertEqual((result.width, result.height), (1024, 600))
        self.assertLessEqual(len(result.jpeg), m.MAX_JPEG_BYTES)
        self.assertEqual(result.jpeg_sha256, hashlib.sha256(result.jpeg).hexdigest())
        self.assertEqual(result.original_sha256, hashlib.sha256(raw).hexdigest())
        self.assertGreaterEqual(result.mean_abs_rgb, 0)
        self.assertIn(result.quality, (98, 95, 92, 90))

    def test_source_hash(self):
        with self.assertRaisesRegex(ValueError, "PNG_HASH_MISMATCH"):
            m.normalize_png(self.raw, expected_sha256="0"*64)

    def test_expected_dimensions(self):
        with self.assertRaisesRegex(ValueError, "PNG_DIMENSIONS_MISMATCH"):
            m.normalize_png(self.raw, expected_dimensions=(640, 360))

    def test_invalid_signature(self):
        with self.assertRaisesRegex(ValueError, "PNG_SOURCE_INVALID"):
            m.normalize_png(b"not a png")

    def test_corrupt_crc(self):
        raw = bytearray(self.raw)
        raw[29] ^= 1
        with self.assertRaisesRegex(ValueError, "PNG_CRC_INVALID"):
            m.normalize_png(bytes(raw))

    def test_truncated(self):
        with self.assertRaises(ValueError):
            m.normalize_png(self.raw[:-1])

    def test_trailing_data(self):
        with self.assertRaisesRegex(ValueError, "PNG_END_INVALID"):
            m.normalize_png(self.raw + b"extra")

    def test_oversize_source(self):
        with patch.object(m, "MAX_SOURCE_BYTES", 100):
            with self.assertRaisesRegex(ValueError, "PNG_SOURCE_INVALID"):
                m.normalize_png(self.raw)

    def test_oversize_dimensions(self):
        data = struct.pack(">IIBBBBB", 100000, 100000, 8, 2, 0, 0, 0)
        chunk = struct.pack(">I", len(data)) + b"IHDR" + data
        chunk += struct.pack(">I", zlib.crc32(b"IHDR" + data))
        raw = self.raw[:8] + chunk + self.raw[33:]
        with self.assertRaisesRegex(ValueError, "PNG_DIMENSIONS_INVALID"):
            m.normalize_png(raw)

    def test_opaque_alpha(self):
        image = np.full((32, 32, 4), 255, np.uint8)
        self.assertEqual(m.normalize_png(png(image)).width, 32)

    def test_transparent_alpha(self):
        image = np.zeros((32, 32, 4), np.uint8)
        with self.assertRaisesRegex(ValueError, "PNG_ALPHA_UNSUPPORTED"):
            m.normalize_png(png(image))

    def test_grayscale(self):
        self.assertEqual(m.normalize_png(png(np.zeros((32, 32), np.uint8))).height, 32)

    def test_jpeg_size_limit(self):
        with patch.object(m, "MAX_JPEG_BYTES", 10):
            with self.assertRaisesRegex(ValueError, "JPEG_SIZE_LIMIT"):
                m.normalize_png(self.raw)

if __name__ == "__main__":
    unittest.main()
