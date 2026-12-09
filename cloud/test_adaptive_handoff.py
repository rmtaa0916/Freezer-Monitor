import hashlib,json,subprocess,unittest
from unittest.mock import Mock,patch
from adaptive_sequence import selected_handoff
from adaptive_live_shadow import observe
A=b'\xff\xd8a\xff\xd9';B=b'\xff\xd8b\xff\xd9';C=b'\xff\xd8c\xff\xd9'
def result(n):
    return {'status':'SHADOW_PANEL_LOCALIZED','digit_shadow':{'status':'DIGIT_SHADOW_CANDIDATE' if n is not None else 'DIGIT_SHADOW_UNCERTAIN','candidate':n}}
class Tests(unittest.TestCase):
    def test_selected_agreement(self):
        q=selected_handoff([result(-82),result(-82),result(None)],[A,B,C],0)
        self.assertEqual(q['candidate'],-82)
        self.assertEqual(q['fingerprint'],hashlib.sha256(A).hexdigest()[:16])
        self.assertIsNone(q['reading']);self.assertFalse(q['validated'])
    def test_reject_missing_selected_conflict_duplicate(self):
        for results,frames,i in (([result(-82),result(-82),result(None)],[A,B,C],2),([result(-82),result(-83)],[A,B],0),([result(-82),result(-82)],[A,A],0),([result(-82)],[A],0)):
            self.assertIsNone(selected_handoff(results,frames,i)['candidate'])
    def test_transport_and_legacy_isolation(self):
        q=dict(status='SHADOW_PANEL_LOCALIZED',sequence_status='DIGIT_SEQUENCE_SHADOW_CANDIDATE',sequence_frames=2,localized_frames=2,candidate_frames=2,handoff=selected_handoff([result(-82),result(-82)],[A,B],0))
        cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_PROFILE_MANIFEST':'[]','FREEZER_ADAPTIVE_DIGIT_SHADOW':'1','FREEZER_ADAPTIVE_HANDOFF':'1'}
        d={'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None}
        def run(q,cfg):
            out={};runner=Mock(return_value=subprocess.CompletedProcess([],0,json.dumps(q).encode(),b''))
            with patch('builtins.print') as log:observe(A,d,cfg,runner,sequence_frames=[A,B],handoff=out)
            self.assertNotIn('-82',log.call_args.args[0])
            return out
        self.assertEqual(run(q,cfg)['candidate'],-82)
        self.assertEqual(d,{'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None})
        self.assertEqual(run(dict(q,handoff=dict(q['handoff'],fingerprint='bad')),cfg),{})
        self.assertEqual(run(dict(q,handoff=dict(q['handoff'],validated=True)),cfg),{})
        self.assertEqual(run(q,dict(cfg,FREEZER_ADAPTIVE_HANDOFF='0')),{})
