"""Synthetic orientation regression for the two independent reflection readers."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from reflection_shadow import _crop, inspect
from segment_reflected import ORIENTATION_ENV, orient_patch, reflected_crop
from segment_shadow import choose
from test_reflection_shadow import PIXELS, ROIS, _frame
import test_segment_reflected as segment_fixture


def _camera_rot180(value):
    # Existing fixture encodes a horizontal mirror. Flip each reflected digit
    # vertically to construct a known 180-degree-inverted camera display.
    a = _frame(*divmod(value, 10))
    for x, y, X, Y in PIXELS:
        a[y:Y, x:X] = a[y:Y, x:X][::-1].copy()
    return a


class OrientationRegression(unittest.TestCase):
    def test_explicit_horizontal_matches_absent(self):
        frame = segment_fixture.ReflectionTests().scene()
        with patch.dict(os.environ, {}, clear=True):
            original = reflected_crop(frame)
            legacy = _crop(_frame(8,2), ROIS[0], 20)
            self.assertIsNotNone(original)
            self.assertEqual(inspect(_frame(8,2), ROIS)["candidate"], -82)
        with patch.dict(os.environ, {ORIENTATION_ENV:"horizontal"}, clear=True):
            np.testing.assert_array_equal(reflected_crop(frame), original)
            np.testing.assert_array_equal(_crop(_frame(8,2), ROIS[0], 20), legacy)

    def test_rot180_both_paths_transform_same_way(self):
        # Rows differ to ensure the extra vertical inversion is exercised.
        frame = segment_fixture.ReflectionTests().scene()
        frame[273:280, 94:128, 2] = 230
        with patch.dict(os.environ, {}, clear=True):
            horizontal = reflected_crop(frame)
            legacy_horizontal = _crop(_frame(8,2), ROIS[0], 20)
        with patch.dict(os.environ, {ORIENTATION_ENV:"rot180"}, clear=True):
            np.testing.assert_array_equal(reflected_crop(frame), horizontal[::-1])
            np.testing.assert_array_equal(_crop(_frame(8,2), ROIS[0], 20), legacy_horizontal[::-1])

    def test_asymmetric_two_five_rotated_pairs(self):
        for value in (82,85,25,52):
            camera = _camera_rot180(value)
            with self.subTest(value=value), patch.dict(os.environ, {ORIENTATION_ENV:"rot180"}, clear=True):
                self.assertEqual(inspect(camera, ROIS)["candidate"], -value)
            swapped = int(str(value).translate(str.maketrans("25", "52")))
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(inspect(camera, ROIS)["candidate"], -swapped)

    def test_unknown_orientation_rejects_reflection_but_not_direct(self):
        for value in ("rotate180", "", "ROT180"):
            with self.subTest(setting=value), patch.dict(os.environ, {ORIENTATION_ENV:value}, clear=True):
                with self.assertRaisesRegex(ValueError, "REFLECTION_ORIENTATION_INVALID"):
                    orient_patch(np.ones((3,3), dtype=np.uint8))
                self.assertIsNone(reflected_crop(segment_fixture.ReflectionTests().scene()))
                self.assertIsNone(inspect(_frame(8,2), ROIS)["candidate"])
                with patch("segment_reader.read_panel", return_value=("82",)*4), \
                     patch("segment_reflected.reflected_votes") as fallback:
                    self.assertEqual(choose(None,None,[]), ("direct", ("82",)*4, "82"))
                    fallback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
