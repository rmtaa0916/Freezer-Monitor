import unittest
import numpy as np
from unittest.mock import patch
from display_diagnostics import recognize_aligned_pair

def uncertain():return {'status':'DIGIT_PAIR_UNCERTAIN','candidate':None,'validated':False}
def candidate(value):return {'status':'ADVISORY_CANDIDATE','candidate':value,'validated':False,'left':{'fit_error':.03},'right':{'fit_error':.04}}

class CropConsensusTests(unittest.TestCase):
    def run_crops(self,results):
        with patch('display_diagnostics.aligned_crop',return_value=bytes(99)),patch('display_diagnostics.recognize_pair',side_effect=results) as read:
            result=recognize_aligned_pair(bytes(640*360),{'status':'ALIGNMENT_OK'})
            self.assertLessEqual(read.call_count,9)
            return result
    def test_nominal_candidate_is_unchanged(self):
        expected=candidate(82);self.assertEqual(self.run_crops([expected]),expected)
    def test_adjacent_agreement_recovers_advisory_only(self):
        result=self.run_crops([uncertain(),candidate(76),candidate(76)]+[uncertain()]*6)
        self.assertEqual(result['candidate'],76);self.assertFalse(result['validated'])
    def test_single_lucky_match_is_rejected(self):
        self.assertIsNone(self.run_crops([uncertain(),candidate(76)]+[uncertain()]*7)['candidate'])
    def test_conflicting_confident_crops_are_rejected(self):
        result=self.run_crops([uncertain(),candidate(76),candidate(76),candidate(78)]+[uncertain()]*5)
        self.assertIsNone(result['candidate']);self.assertTrue(result['crop_consensus']['conflict'])
    def test_nonadjacent_agreement_is_rejected(self):
        self.assertIsNone(self.run_crops([uncertain(),candidate(76)]+[uncertain()]*6+[candidate(76)])['candidate'])
    def test_blank_and_failed_alignment_remain_unavailable(self):
        self.assertIsNone(recognize_aligned_pair(bytes(640*360),{'status':'ALIGNMENT_OK','dx':0,'dy':0,'scale':1,'angle':0})['candidate'])
        with self.assertRaises(ValueError):recognize_aligned_pair(bytes(640*360),{'status':'ALIGNMENT_FAILED'})
    def test_unrelated_noise_is_not_promoted_by_jitter(self):
        rng=np.random.default_rng(2409)
        for _ in range(20):
            frame=rng.integers(0,256,(360,640),dtype=np.uint8).tobytes()
            self.assertIsNone(recognize_aligned_pair(frame,{'status':'ALIGNMENT_OK','dx':0,'dy':0,'scale':1,'angle':0})['candidate'])
