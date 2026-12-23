import unittest
from unittest.mock import patch
import numpy as np
from segment_reflected import reflected_crop
from segment_shadow import choose


@patch.dict("os.environ", {"FREEZER_REFLECTION_ORIENTATION": "horizontal"})
class ReflectionTests(unittest.TestCase):
    def scene(self):
        a = np.zeros((360, 640, 3), np.uint8)
        a[266:316, 92:130, 2] = 120
        a[262:315, 135:174, 2] = 180
        a[280:298, 186:210, 2] = 140
        return a

    def test_translation_and_orientation(self):
        for dx in [-20, 0, 20]:
            crop = reflected_crop(np.roll(self.scene(), dx, axis=1))
            self.assertIsNotNone(crop)
            self.assertGreater(crop[25, 20, 2], crop[25, -20, 2])
            self.assertFalse((crop[:, :, 2] == 140).any())

    def test_missing_or_extra_blobs(self):
        for l, r in [(92,130), (135,174), (186,210)]:
            a = self.scene()
            a[:, l:r] = 0
            self.assertIsNone(reflected_crop(a))
        a = self.scene()
        a[275:307,220:240,2] = 156
        self.assertIsNone(reflected_crop(a))

    def test_glare_bridge_recovers_only_original_digit_pair(self):
        a = self.scene()
        a[285:295, 130:135, 2] = 80
        recovered = reflected_crop(a)
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered.shape, reflected_crop(self.scene()).shape)
        # A bridge that survives the fixed second threshold still rejects.
        a[285:295, 130:135, 2] = 130
        self.assertIsNone(reflected_crop(a))

    def test_narrow_dash_cannot_enable_glare_recovery(self):
        a=self.scene()
        a[285:295, 130:135, 2]=80
        a[280:298, 186:210, 2]=0
        a[285:292, 186:210, 2]=140
        self.assertIsNone(reflected_crop(a))

    def test_dash_merge_does_not_trigger_recovery(self):
        a=self.scene()
        a[285:292, 174:186, 2]=80
        self.assertIsNone(reflected_crop(a))

    def test_dash_pixel_quantization_is_bounded(self):
        # A bloomed dash at 23x21 misses the strict 1.1 ratio by 0.1 px.
        # Keep the existing geometry and accept only the enrolled size band.
        a = self.scene()
        a[280:298,186:210,2] = 0
        a[278:299,186:209,2] = 140
        self.assertIsNotNone(reflected_crop(a))
        a[278:299,186:209,2] = 0
        a[278:299,186:208,2] = 140
        self.assertIsNone(reflected_crop(a))
        a[278:299,186:208,2] = 0
        # Small near-square distractor is outside the calibrated dash band.
        a[284:295,186:198,2] = 140
        self.assertIsNone(reflected_crop(a))

    def test_weak_or_invalid(self):
        for a in (self.scene()//10, self.scene()[:200], None):
            self.assertIsNone(reflected_crop(a))

    @patch("segment_reflected.reflected_votes")
    @patch("segment_reader.read_panel")
    def test_priority_and_conflict(self, direct, reflected):
        direct.return_value = ("83", None, "83", None)
        self.assertEqual(choose(None, None, [])[2], "83")
        reflected.assert_not_called()
        direct.return_value = ("81", None, None, None)
        reflected.return_value = ("80",)*4
        self.assertEqual(choose(None, None, [])[0], "conflict")
        self.assertIsNone(choose(None, None, [])[2])
        direct.return_value = (None,)*4
        self.assertEqual(choose(None, None, [])[2], "80")
        reflected.return_value = ("80", "80", "88", None)
        self.assertIsNone(choose(None, None, [])[2])
