"""F16 alternate native geometry: no image export, camera calls, or validation."""
import unittest
from unittest.mock import Mock
import numpy as np
import panel_profile_f10 as f
from digit_candidate import bank

def primary(**kwargs):
    return dict(status="DIGIT_AMBIGUOUS",hypothesis=3,fit_error=.08274,margin=.01563,**kwargs)

def rect():
    return dict(status="DIGIT_AMBIGUOUS",hypothesis=3,fit_error=.09074,margin=.01042)

def alternate():
    return dict(status="DIGIT_CANDIDATE",hypothesis=3,fit_error=.07452,margin=.01556)

class NativeGeometryRescue(unittest.TestCase):
    def test_same_digit_strict_fit_margin(self):
        z=f.geometry_rescue(primary(),rect(),alternate)
        self.assertEqual(z["hypothesis"],3)
        self.assertEqual(z["geometry"],"BOUNDED_WIDE_SEGMENTS")
        self.assertLessEqual(z["fit_error"],.075)
        self.assertGreaterEqual(z["margin"],.012)
    def test_failed_primary_gates_no_recompute(self):
        for patch in ({"status":"DIGIT_LOW_CONTRAST"}, {"status":"DIGIT_CANDIDATE"},
                      {"fit_error":.091},{"fit_error":float("nan")},
                      {"margin":.0119},{"margin":float("inf")},{"hypothesis":True}):
            p=dict(primary(),**patch);recompute=Mock()
            self.assertEqual(f.geometry_rescue(p,rect(),recompute),p)
            recompute.assert_not_called()
    def test_rectified_corroboration_required(self):
        for patch in ({"hypothesis":9},{"margin":.0079},{"fit_error":.101},{"status":"DIGIT_LOW_CONTRAST"}):
            p=primary();recompute=Mock()
            self.assertEqual(f.geometry_rescue(p,dict(rect(),**patch),recompute),p)
            recompute.assert_not_called()
    def test_alternate_not_promoted_on_disagreement_or_weak_fit(self):
        for patch in ({"hypothesis":9},{"margin":.0119},{"fit_error":.0751},{"fit_error":float("nan")},{"margin":float("inf")},{"status":"DIGIT_AMBIGUOUS"}):
            p=primary()
            self.assertEqual(f.geometry_rescue(p,rect(),lambda:dict(alternate(),**patch)),p)
    def test_original_bank_preserved_all_digits_equally(self):
        for w in (8,9):
            base,labs=bank(w,11)
            wide,wlabs=bank(w,11,True)
            self.assertEqual(wide.shape,(base.shape[0]*4,base.shape[1]))
            self.assertTrue(np.array_equal(np.bincount(wlabs),4*np.bincount(labs)))
            self.assertEqual(set(wlabs),set(range(10)))
            self.assertTrue(np.array_equal(wide.reshape(-1,4,40,w*11)[:,0,:,:].reshape(base.shape),base))
    def test_native_only_candidate_requires_rectified_agreement(self):
        r=dict(status="DIGIT_PAIR_UNCERTAIN",candidate=None,left={"hypothesis":8},right=rect(),validated=False)
        n=dict(status="ADVISORY_CANDIDATE",candidate=83,left={"hypothesis":8},right=alternate(),validated=False)
        self.assertEqual(f.reconcile_digits(r,n)["candidate"],83)
        self.assertIsNone(f.reconcile_digits(dict(r,right={"hypothesis":9}),n)["candidate"])
        self.assertFalse(f.reconcile_digits(r,n)["validated"])

if __name__=="__main__":
    unittest.main()
