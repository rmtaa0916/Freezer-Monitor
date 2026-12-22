import unittest
from evaluate import VARIANTS, strict, candidate, normalized, gamma, border, summarize
import numpy as np


class OfflinePreprocessingTests(unittest.TestCase):
    def test_votes_remain_strict_and_conflict_vetoed(self):
        for votes in (("82","02","82","92"),("80","00","90","90"),("83","03","83","93"),("82","82","82",None)):
            self.assertIsNone(strict(votes))
            self.assertIsNone(candidate(votes,(None,)*4,None))
        self.assertEqual(candidate(("82",)*4,(None,)*4,-82),"82")
        self.assertIsNone(candidate(("82",)*4,(None,)*4,-85))
        self.assertIsNone(candidate(("82",)*4,("85",None,None,None),None))

    def test_normalized_plane_outlier_clipping(self):
        a=np.arange(100,dtype=np.int16).reshape(10,10)
        a[0,0]=-400
        a[9,9]=1000
        raw=normalized(a)
        robust=normalized(a,2,98)
        self.assertEqual((robust.min(),robust.max()),(0,255))
        self.assertGreater(int(robust[7,5])-int(robust[2,5]),int(raw[7,5])-int(raw[2,5]))
        self.assertFalse(normalized(np.ones((5,5)),2,98).any())

    def test_gamma_and_border_preserve_shape_controls(self):
        a=np.array([[0,128,255]],np.uint8)
        self.assertEqual(gamma(a,.8).shape,a.shape)
        self.assertGreater(gamma(a,.8)[0,1],128)
        self.assertLess(gamma(a,1.2)[0,1],128)
        b=border(a)
        np.testing.assert_array_equal(b[1:-1,1:-1],a)
        self.assertFalse(b[0].any())

    def test_summary_counts_recovery_and_errors(self):
        def row(truth,baseline,variant,votes):
            return {"orientation":"rot180","split":"holdout","label":truth,"results":{
                k:{"candidate":baseline if k=="baseline" else variant,"votes":votes} for k in VARIANTS}}
        s=summarize([
            row("82",None,"82",["82","02","82","92"]),
            row("80","80","90",["80","00","90","90"]),
            row(None,None,"80",["80"]*4)])["rot180_holdout"][VARIANTS[1]]
        self.assertEqual(s["correct_recoveries"],1)
        self.assertEqual(s["baseline_correct_regressions"],1)
        self.assertEqual(s["wrong"],1)
        self.assertEqual(s["false_accept_unreadable"],1)
        self.assertEqual(s["leading_8_as_0_variant2"],2)
        self.assertEqual(s["leading_8_as_9_variant4"],2)


if __name__=="__main__":
    unittest.main()
