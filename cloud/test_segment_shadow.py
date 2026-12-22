import os
import unittest
from unittest.mock import patch
import numpy as np

import segment_shadow as shadow
from segment_reader import agree, decode, load_sessions, read_panel


class TestSegmentShadow(unittest.TestCase):
    def test_consensus(self):
        self.assertEqual(agree(["81", None, None, "81"]), "81")
        for votes in [[None]*4, ["81","81",None,None], ["80",None,"80","81"],
                      ["81",None,"80",None]]:
            self.assertIsNone(agree(votes))

    def test_decoding(self):
        a = np.eye(16)
        self.assertEqual(decode(a[[9, 9, 0, 9]]), "88")
        for path in [[9, 9], [9, 11], [9, 1, 2]]:
            self.assertIsNone(decode(a[path]))

    def test_blank_inputs(self):
        sessions = load_sessions()
        for panel in [None, np.zeros((80,140,3), np.uint8),
                      np.full((80,140,3), 255, np.uint8)]:
            self.assertIsNone(agree(read_panel(panel, sessions)))

    def test_only_staging(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(shadow.enabled())
            os.environ["RENDER_SERVICE_ID"] = shadow.SERVICE
            self.assertTrue(shadow.enabled())
            os.environ["FREEZER_ONNX_SHADOW"] = "0"
            self.assertFalse(shadow.enabled())

    def test_bad_reference(self):
        with self.assertRaises(ValueError):
            shadow._bezel(b"invalid")

    def test_bezel(self):
        ref, _ = shadow._load()
        self.assertFalse(ref[231:266, 439:489].any())
        self.assertTrue(ref[217:282, 420:505].any())
