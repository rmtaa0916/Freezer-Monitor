"""Safety checks for the relaxed diagnostic gate; no camera requests."""
import unittest
from calibration_capture import relaxed_threshold_evidence as evidence, relaxed_threshold_consensus as consensus, without_relaxed_threshold

def digit(n,fit,margin,status="DIGIT_AMBIGUOUS"):
    return dict(hypothesis=n,fit_error=fit,margin=margin,status=status)

def pair(left_margin=.0074,right_fit=.07919,sign="NEGATIVE",left=8,right=0):
    return dict(left=digit(left,.05518,left_margin),right=digit(right,right_fit,.01714),sign_candidate=sign)

def row(i,e,frame=None,clock=None,fresh=True,strict=None):
    return (frame if frame is not None else bytes([i]),
        dict(alignment={"status":"ALIGNMENT_OK"},clock_candidate=clock or "2026-12-16T04:22:0%d+08:00"%i,_relaxed_threshold=e),
        {"status":"CLOCK_AGE_CANDIDATE_OK" if fresh else "CLOCK_STALE"},strict is not None,strict)

class RelaxedThresholdTests(unittest.TestCase):
    def test_live_threshold_examples(self):
        self.assertEqual(evidence(pair(),())["candidate"],80)
        self.assertEqual(evidence(pair(.00831,.07342),())["candidate"],80)
        self.assertIsNone(evidence(pair(.00361,.07993),())["candidate"])
        self.assertIsNone(evidence(pair(.0074,.08001),())["candidate"])
    def test_sign_and_contrast_rejected(self):
        self.assertIsNone(evidence(pair(sign="UNVERIFIED"),())["candidate"])
        p=pair();p["left"]["status"]="DIGIT_LOW_CONTRAST"
        self.assertIsNone(evidence(p,())["candidate"])
    def test_confident_conflict(self):
        other=dict(left=digit(9,.05,.02,"DIGIT_CANDIDATE"))
        e=evidence(pair(),(other,))
        self.assertTrue(e["conflict"]);self.assertIsNone(e["candidate"])
    def test_agreement(self):
        e=evidence(pair(),())
        self.assertEqual(consensus([row(1,e),row(2,e)]),("ADVISORY_AGREEMENT",80,2))
    def test_duplicate_stale_and_same_clock(self):
        e=evidence(pair(),())
        for rows in ([row(1,e),row(2,e,frame=b"\x01")],
                     [row(1,e),row(2,e,fresh=False)],
                     [row(1,e),row(2,e,clock="2026-12-16T04:22:01+08:00")]):
            self.assertIsNone(consensus(rows)[1])
    def test_conflicting_frames(self):
        e=evidence(pair(),()); other=evidence(pair(left=9),())
        self.assertEqual(consensus([row(1,e),row(2,other)])[0],"CONFLICT")
        self.assertEqual(consensus([row(1,e),row(2,e),row(3,{},strict=90)])[0],"CONFLICT")
    def test_sidecar_removed(self):
        self.assertEqual(without_relaxed_threshold({"reading":None,"_relaxed_threshold":{"candidate":80}}),{"reading":None})
