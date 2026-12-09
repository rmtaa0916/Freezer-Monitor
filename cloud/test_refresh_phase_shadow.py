import unittest
from refresh_phase_shadow import observe
from digit_candidate import bank,recognize_pair
import numpy as np
def entry(i,v,contrast=(170,170),aligned=True,fresh=True,stamp=None):
    clock='2026-12-09T15:46:0'+str(i if stamp is None else stamp)+'+08:00'
    d=dict(clock_candidate=clock,alignment=dict(status='ALIGNMENT_OK' if aligned else 'ALIGNMENT_FAILED'),recognition=dict(status='ADVISORY_CANDIDATE' if v is not None else 'DIGIT_PAIR_UNCERTAIN',candidate=v,validated=False),left=dict(contrast=contrast[0]),right=dict(contrast=contrast[1]))
    return (bytes([i]),d,dict(status='CLOCK_AGE_CANDIDATE_OK' if fresh else 'CLOCK_STALE'),v is not None,v)
class RefreshTests(unittest.TestCase):
    def test_two_whole_pairs_agree(self):
        r=observe([entry(0,62),entry(1,None,(12,160)),entry(2,62)])
        self.assertEqual(r['status'],'SHADOW_REFRESH_AGREEMENT')
        self.assertIsNone(r['reading'])
        self.assertEqual(r['contrast_spread'],[158,10])
    def test_transition_conflict(self):
        self.assertEqual(observe([entry(0,62),entry(1,61),entry(2,62)])['status'],'SHADOW_REFRESH_CONFLICT')
    def test_never_join_partial_digits(self):
        self.assertEqual(observe([entry(0,None,(170,12)),entry(1,None,(12,170)),entry(2,None)])['status'],'SHADOW_REFRESH_UNCERTAIN')
    def test_duplicate_and_same_timestamp(self):
        a=entry(0,62)
        self.assertEqual(observe([a,a])['status'],'SHADOW_REFRESH_UNCERTAIN')
        self.assertEqual(observe([a,entry(1,62,stamp=0)])['status'],'SHADOW_REFRESH_UNCERTAIN')
    def test_alignment_freshness_and_span(self):
        for entries in ([entry(0,62,aligned=False),entry(1,62)],[entry(0,62,fresh=False),entry(1,62)],[entry(0,62),entry(7,62)]):
            self.assertEqual(observe(entries)['status'],'SHADOW_REFRESH_UNCERTAIN')
    def test_single_complete_pair_not_consensus(self):
        self.assertEqual(observe([entry(0,None),entry(1,62),entry(2,None)])['status'],'SHADOW_REFRESH_UNCERTAIN')
