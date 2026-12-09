import unittest,subprocess,json
from unittest.mock import Mock,patch
from adaptive_sequence import pack,unpack,safe_sequence
from adaptive_live_shadow import observe,TIMEOUT
A=b'\xff\xd8a\xff\xd9';B=b'\xff\xd8b\xff\xd9';C=b'\xff\xd8c\xff\xd9'
def result(n):
    return {'status':'SHADOW_PANEL_LOCALIZED','digit_shadow':{'status':'DIGIT_SHADOW_CANDIDATE','candidate':n}}
class Tests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(unpack(pack([A,B,C])),[A,B,C])
        for frames in ([],[A,A],[A,B,C,A],[b'bad']):
            with self.assertRaises(ValueError):pack(frames)
        for raw in (pack([A])[:-1],pack([A])+b'x',b'\x04'):
            with self.assertRaises(ValueError):unpack(raw)
    def test_refresh_conflict(self):
        self.assertEqual(safe_sequence([result(-82),result(-83)])['sequence_status'],'DIGIT_SEQUENCE_UNCERTAIN')
        self.assertEqual(safe_sequence([result(-82),result(-82),result(-83)])['sequence_status'],'DIGIT_SEQUENCE_UNCERTAIN')
        self.assertEqual(safe_sequence([result(-82)])['sequence_status'],'DIGIT_SEQUENCE_UNCERTAIN')
    def test_no_temperature_escape(self):
        q=safe_sequence([result(-82),result(-82)])
        self.assertEqual(q['sequence_status'],'DIGIT_SEQUENCE_SHADOW_CANDIDATE')
        self.assertNotIn('candidate',q);self.assertNotIn('reading',q)
        q.update(status='SHADOW_PANEL_LOCALIZED',sequence_frames=2,reading=-82)
        run=Mock(return_value=subprocess.CompletedProcess([],0,json.dumps(q).encode(),b''))
        cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_PROFILE_MANIFEST':'[]','FREEZER_ADAPTIVE_DIGIT_SHADOW':'1'}
        d={'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None}
        with patch('builtins.print') as log:self.assertTrue(observe(A,d,cfg,run,sequence_frames=[A,B]))
        self.assertNotIn('-82',log.call_args.args[0]);self.assertIsNone(d['reading'])
        args,kw=run.call_args;self.assertEqual(args[0][-1],'--digit-sequence')
        self.assertEqual(kw['timeout'],TIMEOUT)
        self.assertEqual(unpack(kw['input'].split(b'\n',1)[1]),[A,B])
    def test_no_extra_acquisition_on_timeout(self):
        run=Mock(side_effect=subprocess.TimeoutExpired('worker',TIMEOUT))
        cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_PROFILE_MANIFEST':'[]','FREEZER_ADAPTIVE_DIGIT_SHADOW':'1'}
        d={'alignment':{'status':'ALIGNMENT_FAILED'}}
        with patch('builtins.print'):self.assertTrue(observe(A,d,cfg,run,sequence_frames=[A,B]))
        run.assert_called_once()
    def test_fresh_selection(self):
        from calibration_capture import select_frame
        diag={'clock_candidate':'2026-12-09T20:00:00+08:00','alignment':{'status':'ALIGNMENT_FAILED'}}
        shadow=[]
        with patch('calibration_capture.diagnose',return_value=diag),patch('calibration_capture.freshness_candidate',side_effect=[{'status':'CLOCK_AGE_CANDIDATE_OK'},{'status':'CLOCK_STALE'}]),patch('builtins.print'):
            select_frame([A,B,A],None,0,1,None,shadow)
        self.assertEqual(shadow,[A])
