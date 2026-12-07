import unittest
import numpy as np
from digit_candidate import bank,classify,recognize_pair

class DigitCandidateTests(unittest.TestCase):
    def test_all_ten_synthetic_shapes(self):
        for w in (8,9):
            b,labels=bank(w,11)
            for digit in range(10):
                # Synthetic unclipped/blurred templates, no real camera data.
                index=np.flatnonzero(labels==digit)[len(np.flatnonzero(labels==digit))//2]
                p=np.rint(110+145*b[index]).astype(np.uint8).tobytes()
                result=classify(p,w,11)
                self.assertEqual(result["hypothesis"],digit)
    def test_blank_rejected(self):
        self.assertEqual(classify(bytes(99),9,11)["status"],"DIGIT_LOW_CONTRAST")
        self.assertIsNone(recognize_pair(bytes(99),bytes(88))["candidate"])
    def test_bad_size(self):
        self.assertEqual(classify(b"bad",9,11)["status"],"DIGIT_INPUT_REJECTED")
    def test_pair_is_never_validated(self):
        self.assertFalse(recognize_pair(bytes(99),bytes(88))["validated"])
