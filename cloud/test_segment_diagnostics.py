"""Development-only OCR geometry diagnostics and behavior-preservation tests."""
import json
import os
import unittest
from unittest.mock import patch

import numpy as np

import segment_shadow as shadow
from segment_geometry import rectify
from segment_reflected import _leading_probe, reflected_crop, reflected_votes


class GeometryDiagnosticsTests(unittest.TestCase):
    def scene(self):
        a = np.zeros((360,640,3), np.uint8)
        a[266:316,92:130,2] = 120
        a[262:315,135:174,2] = 180
        a[280:298,186:210,2] = 140
        return a

    def same_crop(self, image):
        before = image.copy()
        plain = reflected_crop(image)
        diag = {}
        observed = reflected_crop(image,diagnostics=diag)
        np.testing.assert_array_equal(before,image)
        if plain is None:
            self.assertIsNone(observed)
        else:
            np.testing.assert_array_equal(plain,observed)
        json.dumps(diag,allow_nan=False)
        return diag

    @patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"rot180"})
    def test_normalized_e_raw_orientation_and_missing_segment(self):
        # Construct asymmetric corrected pixels and reverse them into the
        # raw camera box. These are diagnostic controls, not validation of 9.
        q = np.zeros((50,40),np.int16)
        for cx,cy in ((.28,.70),(.28,.30),(.86,.70),(.86,.30)):
            i,j = round(cx*39),round(cy*49)
            q[j-4:j+5,i-4:i+5] = 180
        raw = np.zeros((120,225),np.int16)
        raw[30:80,60:100] = q[::-1,::-1]
        box = (60,30,40,50,1000)
        probe = _leading_probe(raw,0,180,box)
        self.assertEqual(probe["reason"],"MEASURED")
        self.assertAlmostEqual(probe["e_over_f"],1.)
        self.assertAlmostEqual(probe["e_over_c"],1.)
        i,j = round(.28*39),round(.70*49)
        q[j-4:j+5,i-4:i+5] = 0
        raw[30:80,60:100] = q[::-1,::-1]
        probe = _leading_probe(raw,0,180,box)
        self.assertEqual(probe["e_span"],0.)
        self.assertEqual(probe["e_over_f"],0.)
        raw.fill(0)
        probe = _leading_probe(raw,0,180,box)
        self.assertIsNone(probe["e_over_c"])
        self.assertIsNone(probe["e_over_f"])
        self.assertEqual(_leading_probe(raw,0,10,box),{"reason":"GEOMETRY"})
        with patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"horizontal"}):
            self.assertEqual(_leading_probe(raw,0,180,box),{"reason":"ORIENTATION"})

    @patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"rot180"})
    def test_reflection_default_and_existing_glare_split_are_identical(self):
        a = self.scene()
        diag = self.same_crop(a)
        self.assertEqual(diag["reason"],"ALIGNED")
        self.assertEqual(diag["crop_path"],"DEFAULT_40")
        self.assertEqual(diag["leading_segments"]["reason"],"MEASURED")
        self.assertEqual(diag["components_40"]["count"],3)
        a[285:295,130:135,2] = 80
        diag = self.same_crop(a)
        self.assertEqual(diag["crop_path"],"SPLIT_50")
        self.assertEqual(diag["components_40"]["count"],2)
        self.assertEqual(diag["components_50"]["count"],3)

    @patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"rot180"})
    def test_narrow_diagnostics_use_selected_lower_threshold_tens_box(self):
        a = np.zeros((360,640,3),np.uint8)
        z = a[230:350,35:260,2]
        z[42:81,57:72] = 76
        z[30:85,99:142] = 76
        z[45:67,149:174] = 76
        z[43:80,58:71] = 141
        z[31:84,99:141] = 201
        z[46:67,150:173] = 160
        diag = self.same_crop(a)
        self.assertTrue(diag["narrow_used"])
        self.assertEqual(diag["crop_path"],"NARROW_35")
        self.assertEqual(diag["leading_segments"]["bbox"],[99,30,43,55])

    def test_reflection_reasons(self):
        diag = {}
        self.assertIsNone(reflected_crop(None,diagnostics=diag))
        self.assertEqual(diag["reason"],"GEOMETRY")
        self.assertEqual(self.same_crop(self.scene()//10)["reason"],"LOW_RED_SPAN")
        a = self.scene()
        a[275:307,220:240,2] = 156
        self.assertEqual(self.same_crop(a)["reason"],"COMPONENT_COUNT")
        a = self.scene()
        a[280:298,186:210,2] = 0
        a[278:299,186:205,2] = 140
        diag = self.same_crop(a)
        self.assertEqual(diag["reason"],"GEOMETRY_CHECKS")
        self.assertIn("DASH_ASPECT",diag["failed_checks"])
        a = np.roll(self.scene(),-52,axis=1)
        self.assertEqual(self.same_crop(a)["reason"],"PADDING_OUT_OF_BOUNDS")
        with patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"invalid"}):
            self.assertEqual(self.same_crop(self.scene())["reason"],"ORIENTATION_INVALID")

    @patch.dict(os.environ,{"FREEZER_REFLECTION_ORIENTATION":"rot180"})
    def test_probe_failure_does_not_reject_valid_crop(self):
        a = self.scene()
        plain = reflected_crop(a)
        with patch("segment_reflected._leading_probe", side_effect=ValueError):
            diag = {}
            np.testing.assert_array_equal(plain,reflected_crop(a,diagnostics=diag))
        self.assertEqual(diag["leading_segments"],{"reason":"PROBE_UNAVAILABLE"})

    def test_inference_policy_and_session_count(self):
        a = self.scene()
        with patch.dict(os.environ,{"FREEZER_REFLECTION_PREPROCESSING":"invalid"}):
            diag = {}
            self.assertIsNone(reflected_votes(a,[],diagnostics=diag))
            self.assertEqual(diag["inference_reason"],"PREPROCESS_POLICY_INVALID")
        with patch.dict(os.environ,{"FREEZER_REFLECTION_PREPROCESSING":"detail08_crnn_red_gamma12"}):
            diag = {}
            self.assertIsNone(reflected_votes(a,[],diagnostics=diag))
            self.assertEqual(diag["inference_reason"],"SESSION_COUNT")

    def test_direct_geometry_diagnostics_never_change_registration(self):
        image = np.random.default_rng(911).integers(0,256,(360,640,3),dtype=np.uint8)
        expected,reason = rectify(image,image)
        diag = {}
        actual,actual_reason = rectify(image,image,diagnostics=diag)
        self.assertEqual(reason,"ALIGNED")
        self.assertEqual(reason,actual_reason)
        np.testing.assert_array_equal(actual,expected)
        self.assertEqual(diag["reason"],"ALIGNED")
        self.assertFalse(diag["boundary"])
        diag = {}
        self.assertEqual(rectify(None,image,diagnostics=diag),(None,"GEOMETRY"))
        self.assertEqual(diag["reason"],"GEOMETRY")
        with patch("segment_geometry.cv2.minMaxLoc",return_value=(0.,.7,(0,0),(2,2))):
            diag = {}
            self.assertEqual(rectify(image,image,diagnostics=diag),(None,"BEZEL_UNCERTAIN"))
            self.assertEqual(diag["reason"],"BEZEL_SCORE")
            self.assertFalse(diag["boundary"])
        with patch("segment_geometry.cv2.minMaxLoc",return_value=(0.,1.,(0,0),(0,0))):
            diag = {}
            self.assertEqual(rectify(image,image,diagnostics=diag),(None,"BEZEL_UNCERTAIN"))
            self.assertEqual(diag["reason"],"BEZEL_BOUNDARY")
            self.assertTrue(diag["boundary"])

    def test_shadow_priority_and_conflict_unchanged(self):
        with patch("segment_reader.read_panel",return_value=("80",None,"80",None)), \
                patch("segment_reflected.reflected_votes") as reflect:
            diag = {}
            self.assertEqual(shadow.choose(None,None,[],diagnostics=diag),
                             shadow.choose(None,None,[]))
            self.assertEqual(diag["reflection"],{"reason":"DIRECT_PRIORITY"})
            reflect.assert_not_called()
        with patch("segment_reader.read_panel",return_value=("81",None,None,None)), \
                patch("segment_reflected.reflected_votes",return_value=("80",)*4), \
                patch("segment_reflected.leading_digit_structure",return_value="consistent"):
            diag = {}
            self.assertEqual(shadow.choose(None,None,[],diagnostics=diag),
                             ("conflict",("80",)*4,None))

    def test_logging_gate_production_cannot_enable(self):
        flag = {"FREEZER_ONNX_STAGING_ENABLED":"1",
                "FREEZER_ONNX_GEOMETRY_DIAGNOSTICS":"1",
                "RENDER_SERVICE_ID":"srv-dcl2smafngtc739tu160"}
        fp = "0123456789abcdef"
        with patch.dict(os.environ,flag,clear=True):
            self.assertTrue(shadow.geometry_diagnostics_enabled(fp))
            self.assertFalse(shadow.geometry_diagnostics_enabled("x\n"+fp))
            self.assertFalse(shadow.geometry_diagnostics_enabled(None))
            os.environ["RENDER_SERVICE_ID"] = shadow.SERVICE
            self.assertFalse(shadow.geometry_diagnostics_enabled(fp))
            os.environ["RENDER_SERVICE_ID"] = flag["RENDER_SERVICE_ID"]
            os.environ["FREEZER_ONNX_GEOMETRY_DIAGNOSTICS"] = "0"
            self.assertFalse(shadow.geometry_diagnostics_enabled(fp))

    def test_advisory_four_vote_gate_remains_strict(self):
        frame = {"jpeg":b"synthetic", "fingerprint":"0123456789abcdef"}
        with patch.object(shadow,"_state",(None,[])), \
             patch.object(shadow,"enabled",return_value=True), \
             patch.object(shadow,"_decode",return_value=None), \
             patch("segment_geometry.rectify",return_value=(None,"GEOMETRY")), \
             patch.object(shadow,"choose",return_value=("direct",("80",None,"80",None),"80")) as choose:
            self.assertIsNone(shadow.advisory(frame))
            choose.assert_called_once_with(None,None,[])
            choose.return_value = ("reflection",("80",)*4,"80")
            result = shadow.advisory(frame)
            self.assertEqual(result["digits"],"80")
            self.assertFalse(result["validated"])
            self.assertFalse(result["alert_eligible"])


if __name__ == "__main__":
    unittest.main()
