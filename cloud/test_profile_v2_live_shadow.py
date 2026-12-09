import unittest
from unittest.mock import patch
from profile_v2_live_shadow import observe
class LiveProfileTests(unittest.TestCase):
    def setUp(self):
        self.d={'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None}
        self.config={'FREEZER_PANEL_PROFILE_V2_REFERENCE':'synthetic-private-ref'}
    def test_default_disabled(self):
        with patch('profile_v2_live_shadow.decode_gray') as decode:
            self.assertFalse(observe(b'x',self.d,{}))
        decode.assert_not_called()
    def test_no_override_of_accepted_alignment(self):
        with patch('profile_v2_live_shadow.decode_gray') as decode:
            self.assertFalse(observe(b'x',{'alignment':{'status':'ALIGNMENT_OK'}},self.config))
        decode.assert_not_called()
    def test_shadow_logs_no_value_or_reference_and_keeps_original_failure(self):
        result={'alignment':{'status':'ALIGNMENT_OK','score':.99,'anchor_scores':[.98,.99,.99],'margin':.08,'dx':0,'dy':0},'shadow_recognition':{'status':'ADVISORY_CANDIDATE','candidate':80}}
        with patch('profile_v2_live_shadow.decode_gray',return_value=b'gray'),patch('profile_v2_live_shadow.inspect',return_value=result) as replay,patch('builtins.print') as log:
            self.assertTrue(observe(b'x',self.d,self.config))
        replay.assert_called_once_with(b'gray','synthetic-private-ref')
        msg=log.call_args.args[0]
        self.assertIn('alignment=ALIGNMENT_OK',msg)
        self.assertNotIn('synthetic-private-ref',msg)
        self.assertNotIn('candidate=80',msg)
        self.assertEqual(self.d,{'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None})
    def test_failure_falls_back(self):
        with patch('profile_v2_live_shadow.decode_gray',side_effect=ValueError),patch('builtins.print'):
            self.assertFalse(observe(b'x',self.d,self.config))
