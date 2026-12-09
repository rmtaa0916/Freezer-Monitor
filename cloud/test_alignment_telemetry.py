import unittest, math
from alignment_telemetry import alignment_summary
class AlignmentTelemetryTests(unittest.TestCase):
    def sample(self):
        return dict(alignment=dict(status='ALIGNMENT_FAILED',score=.82,margin=.034,dx=32,dy=24,scale=1.,angle=0.,anchor_scores=[.9,.71,.83]))
    def test_failure_boundary(self):
        self.assertIn('boundary=1',alignment_summary(self.sample()))
        self.assertIn('min_anchor=0.71',alignment_summary(self.sample()))
    def test_success(self):
        d=self.sample();d['alignment'].update(status='ALIGNMENT_OK',dx=1,dy=24,score=.84,margin=.04,anchor_scores=[.83,.85,.84])
        self.assertIn('boundary=0',alignment_summary(d))
    def test_malformed_and_private_strings_rejected(self):
        for v in (None,'private string',math.nan,math.inf,True,10000):
            d=self.sample();d['alignment']['dx']=v
            self.assertIsNone(alignment_summary(d))
        self.assertIsNone(alignment_summary({'alignment':None}))
    def test_only_fixed_fields(self):
        d=self.sample();d['alignment']['extra']='private data'
        self.assertNotIn('private',alignment_summary(d))
