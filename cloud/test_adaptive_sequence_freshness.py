import unittest
from unittest.mock import patch

from calibration_capture import select_frame
from monitor_readiness import parse_clock


class AdaptiveSequenceFreshnessTests(unittest.TestCase):
    def run_selection(self, seconds, previous=None, frames=None):
        frames=frames or [b'\xff\xd8'+bytes([i])+b'\xff\xd9' for i in range(len(seconds))]
        diagnostics=[{
            'clock_candidate':'2026-12-09T20:00:'+str(s).zfill(2)+'+08:00',
            'alignment':{'status':'ALIGNMENT_FAILED'},
        } for s in seconds]
        started=parse_clock('2026-12-09T20:00:10+08:00')
        shadow=[]
        with patch('calibration_capture.diagnose',side_effect=diagnostics),patch('builtins.print'):
            selected,diag,fresh=select_frame(frames,None,started,started+1,previous,shadow)
        return shadow,selected,diag,fresh

    def test_distinct_increasing_camera_clocks_within_four_seconds(self):
        shadow,selected,_,fresh=self.run_selection([6,8,10])
        self.assertEqual(len(shadow),3)
        self.assertEqual(selected,shadow[-1])
        self.assertEqual(fresh['status'],'CLOCK_AGE_CANDIDATE_OK')

    def test_same_clock_distinct_jpegs_abstain_without_changing_selection(self):
        shadow,selected,diag,fresh=self.run_selection([8,8])
        self.assertEqual(shadow,[])
        self.assertEqual(selected,b'\xff\xd8\x00\xff\xd9')
        self.assertEqual(diag['clock_candidate'],'2026-12-09T20:00:08+08:00')
        self.assertEqual(fresh['status'],'CLOCK_AGE_CANDIDATE_OK')

    def test_reversed_and_over_span_clocks_abstain(self):
        for seconds in ([10,9],[5,10],[8,10,9]):
            with self.subTest(seconds=seconds):
                shadow,selected,diag,_=self.run_selection(seconds)
                self.assertEqual(shadow,[])
                self.assertEqual(diag['clock_candidate'],'2026-12-09T20:00:10+08:00')

    def test_stale_relative_to_previous_cycle_is_not_admitted(self):
        shadow,selected,_,_=self.run_selection([6,8,10],previous='2026-12-09T20:00:06+08:00')
        self.assertEqual(len(shadow),2)
        self.assertEqual(selected,shadow[-1])

    def test_identical_jpeg_is_not_a_second_vote(self):
        frame=b'\xff\xd8a\xff\xd9'
        shadow,selected,diag,_=self.run_selection([8],frames=[frame,frame])
        self.assertEqual(shadow,[frame])
        self.assertEqual(selected,frame)
        self.assertEqual(diag['frame_selection']['distinct_frames'],1)

    def test_reported_fresh_but_invalid_clock_cannot_bypass_guard(self):
        bad={'clock_candidate':'2026-12-09T20:00:08+00:00','alignment':{'status':'ALIGNMENT_FAILED'}}
        shadow=[]
        with patch('calibration_capture.diagnose',return_value=bad),patch('calibration_capture.freshness_candidate',return_value={'status':'CLOCK_AGE_CANDIDATE_OK'}),patch('builtins.print'):
            select_frame([b'\xff\xd8a\xff\xd9'],None,0,1,None,shadow)
        self.assertEqual(shadow,[])
