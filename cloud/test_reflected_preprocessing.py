"""Regression tests for fixed opt-in reflected preprocessing."""
import os
import unittest
from unittest.mock import patch
import numpy as np
import cv2
from segment_reflected import PREPROCESSING_ENV, reflected_inputs, reflected_votes


class ReflectedPreprocessingTests(unittest.TestCase):
    def scene(self):
        a=np.full((67,88,3),20,np.uint8)
        a[10:56,10:18,2]=180
        a[25:32,10:36,2]=125
        a[10:56,32:39,2]=220
        a[25:32,52:76,2]=95
        return a

    def test_baseline_exact_and_implicit(self):
        a=self.scene()
        expected=[cv2.normalize(g,None,0,255,cv2.NORM_MINMAX) for g in
                  (cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),a[:,:,2])]
        for env in ({},{PREPROCESSING_ENV:"baseline"}):
            with patch.dict(os.environ,env,clear=True):
                result=reflected_inputs(a)
            for x,y in zip(result,expected):
                np.testing.assert_array_equal(x,y)

    def test_detail_immutable_shape_and_range(self):
        a=self.scene()
        backup=a.copy()
        with patch.dict(os.environ,{PREPROCESSING_ENV:"baseline"},clear=True):
            baseline=reflected_inputs(a)
        with patch.dict(os.environ,{PREPROCESSING_ENV:"detail08"},clear=True):
            result=reflected_inputs(a)
            again=reflected_inputs(a)
        np.testing.assert_array_equal(a,backup)
        self.assertTrue(any(not np.array_equal(x,y) for x,y in zip(baseline,result)))
        for x,y in zip(result,again):
            self.assertEqual(x.shape,a.shape[:2])
            self.assertEqual(x.dtype,np.uint8)
            np.testing.assert_array_equal(x,y)

    def test_gamma_darken_preserve_extrema(self):
        a=self.scene()
        with patch.dict(os.environ,{PREPROCESSING_ENV:"baseline"},clear=True):
            baseline=reflected_inputs(a)
        with patch.dict(os.environ,{PREPROCESSING_ENV:"gamma15"},clear=True):
            result=reflected_inputs(a)
        for x,y in zip(result,baseline):
            self.assertEqual(x.shape,y.shape)
            self.assertEqual(x.dtype,np.uint8)
            self.assertTrue(np.all(x<=y))
            self.assertEqual((x.min(),x.max()),(0,255))
            self.assertTrue(np.any(x!=y))

    def test_only_crnn_red_input_is_modified(self):
        a=self.scene()
        with patch.dict(os.environ,{PREPROCESSING_ENV:"detail08"},clear=True):
            g,r=reflected_inputs(a)
        with patch.dict(os.environ,{PREPROCESSING_ENV:"detail08_crnn_red_gamma12"},clear=True), \
             patch("segment_reflected.reflected_crop",return_value=a), \
             patch("segment_reader.infer",side_effect=("82","82","82","82")) as infer:
            self.assertEqual(reflected_votes(None,["CRNN","SVTR"]),("82",)*4)
            args=[c.args for c in infer.call_args_list]
            self.assertEqual([c[0] for c in args],["CRNN","CRNN","SVTR","SVTR"])
            np.testing.assert_array_equal(args[0][1],g)
            np.testing.assert_array_equal(args[2][1],g)
            np.testing.assert_array_equal(args[3][1],r)
            self.assertTrue(np.any(args[1][1]!=r))
            self.assertTrue(np.all(args[1][1]<=r))
        with patch.dict(os.environ,{PREPROCESSING_ENV:"detail08_crnn_red_gamma12"},clear=True), \
             patch("segment_reflected.reflected_crop",return_value=a), \
             patch("segment_reader.infer") as infer:
            self.assertIsNone(reflected_votes(None,["CRNN"]))
            infer.assert_not_called()

    def test_unknown_policy_does_not_infer(self):
        for invalid in ("", "auto", "detail", "DETAIL08"):
            with patch.dict(os.environ,{PREPROCESSING_ENV:invalid},clear=True), \
                 patch("segment_reflected.reflected_crop",return_value=self.scene()), \
                 patch("segment_reader.infer") as infer:
                self.assertIsNone(reflected_votes(None,["one","two"]))
                infer.assert_not_called()

    def test_vote_order_both_modes_no_fallback(self):
        for mode in ("detail08","gamma15","detail08_crnn_red_gamma12"):
            with patch.dict(os.environ,{PREPROCESSING_ENV:mode},clear=True), \
                 patch("segment_reflected.reflected_crop",return_value=self.scene()), \
                 patch("segment_reader.infer",side_effect=("82","02","82","92")) as infer:
                self.assertEqual(reflected_votes(None,["CRNN","SVTR"]),("82","02","82","92"))
                self.assertEqual([c.args[0] for c in infer.call_args_list],["CRNN","CRNN","SVTR","SVTR"])
                self.assertEqual(infer.call_count,4)


if __name__=="__main__":
    unittest.main()
