import unittest
from unittest.mock import patch
from calibration_capture import select_frame
class SequenceTelemetryTests(unittest.TestCase):
    def diagnostic(self,score,value,clock):
        return dict(clock_candidate=clock,alignment=dict(status='ALIGNMENT_OK' if score>=.83 else 'ALIGNMENT_FAILED',score=score,margin=.05,dx=0,dy=24,scale=1.,angle=0.,anchor_scores=[score,score,score]),recognition=dict(status='ADVISORY_CANDIDATE' if value is not None else 'DIGIT_PAIR_UNCERTAIN',candidate=value,validated=False))
    def test_logs_distinct_frames_without_changing_selection(self):
        a=b'\xff\xd8a\xff\xd9';b=b'\xff\xd8b\xff\xd9'
        d1=self.diagnostic(.0241,None,'2026-12-09T13:41:00+08:00')
        d2=self.diagnostic(.84,81,'2026-12-09T13:41:01+08:00')
        fresh={'status':'CLOCK_AGE_CANDIDATE_OK','verified':False}
        with patch('calibration_capture.diagnose',side_effect=[d1,d2]) as diag,patch('calibration_capture.freshness_candidate',return_value=fresh),patch('builtins.print') as log:
            frame,result,f=select_frame((a,b,a),None,0,1,None)
        self.assertEqual(frame,b);self.assertEqual(result['recognition']['candidate'],81);self.assertEqual(diag.call_count,2)
        lines=[x.args[0] for x in log.call_args_list if x.args[0].startswith('CAPTURE_SEQUENCE_FRAME')]
        self.assertEqual(len(lines),2)
        self.assertIn('selected=0',lines[0]);self.assertIn('score=0.0241',lines[0]);self.assertIn('selected=1',lines[1]);self.assertNotIn('candidate=81',' '.join(lines))
    def test_conflicting_frames_still_uncertain(self):
        a=b'\xff\xd8a\xff\xd9';b=b'\xff\xd8b\xff\xd9'
        d1=self.diagnostic(.84,80,'2026-12-09T13:41:00+08:00')
        d2=self.diagnostic(.84,81,'2026-12-09T13:41:01+08:00')
        with patch('calibration_capture.diagnose',side_effect=[d1,d2]),patch('calibration_capture.freshness_candidate',return_value={'status':'CLOCK_AGE_CANDIDATE_OK','verified':False}),patch('builtins.print'):
            _,r,_=select_frame((a,b),None,0,1,None)
        self.assertIsNone(r['recognition']['candidate']);self.assertTrue(r['frame_selection']['conflict'])
