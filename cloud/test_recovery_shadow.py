import unittest
from unittest.mock import patch
from recovery_shadow import observe
class RecoveryShadowTests(unittest.TestCase):
    def test_success_not_reanalyzed(self):
        with patch('recovery_shadow.decode_gray') as decoder:
            observe(b'jpeg',{'alignment':{'status':'ALIGNMENT_OK'}},'ref')
        decoder.assert_not_called()
    def test_candidate_logs_only_and_preserves_failure(self):
        d={'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None}
        result=dict(status='SHADOW_GEOMETRY_CANDIDATE',score=.95,min_anchor=.9,margin=.1,params=[52,20,1,0])
        with patch('recovery_shadow.decode_gray',return_value=b'gray'),patch('recovery_shadow.shadow_search',return_value=result) as search,patch('builtins.print') as log:
            self.assertIsNone(observe(b'jpeg',d,'ref'))
        search.assert_called_once_with(b'gray','ref')
        self.assertEqual(d,{'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None})
        self.assertIn('status=SHADOW_GEOMETRY_CANDIDATE',log.call_args.args[0])
    def test_failure_is_nonfatal(self):
        with patch('recovery_shadow.decode_gray',side_effect=ValueError),patch('builtins.print') as log:
            self.assertIsNone(observe(b'bad',{'alignment':{'status':'ALIGNMENT_FAILED'}},'ref'))
        log.assert_called_once_with('CAPTURE_SHADOW_GEOMETRY_UNAVAILABLE',flush=True)
