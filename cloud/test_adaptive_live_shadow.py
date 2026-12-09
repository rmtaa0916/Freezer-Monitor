import json,subprocess,unittest
from unittest.mock import Mock,patch
from adaptive_live_shadow import observe,TIMEOUT
class Tests(unittest.TestCase):
    def setUp(self):
        self.d={'alignment':{'status':'ALIGNMENT_FAILED'},'reading':None}
        self.sample=b'\xff\xd8abc\xff\xd9'
        self.cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_PROFILE_MANIFEST':'[]','FREEZER_ADAPTIVE_SYSTEM_PYTHON':'1'}
    def test_default_off_and_existing_success(self):
        run=Mock()
        self.assertFalse(observe(self.sample,self.d,{},run))
        self.assertFalse(observe(self.sample,{'alignment':{'status':'ALIGNMENT_OK'}},self.cfg,run))
        run.assert_not_called()
    def test_bound_and_no_secret_in_argv_or_env(self):
        run=Mock(return_value=subprocess.CompletedProcess([],0,b'{"status":"SHADOW_PANEL_LOCALIZED","score":0.99,"reading":-80}',b''))
        with patch('builtins.print') as log:self.assertTrue(observe(self.sample,self.d,self.cfg,run))
        args,kw=run.call_args
        self.assertEqual(args[0][0],'/usr/bin/python3');self.assertEqual(kw['timeout'],TIMEOUT)
        self.assertEqual(kw['input'],b'[]\n'+self.sample)
        self.assertNotIn('FREEZER_ADAPTIVE_PROFILE_MANIFEST',kw['env'])
        self.assertNotIn('-80',log.call_args.args[0]);self.assertIsNone(self.d['reading'])
    def test_timeout_no_extra_shadow(self):
        run=Mock(side_effect=subprocess.TimeoutExpired('worker',TIMEOUT,stderr=b'ADAPTIVE_STAGE_IMPORT\nADAPTIVE_STAGE_MATCHING\n'))
        with patch('builtins.print') as log:self.assertTrue(observe(self.sample,self.d,self.cfg,run))
        self.assertIn('reason=WORKER_TIMEOUT stage=MATCHING',log.call_args.args[0])
        run.assert_called_once()
    def test_invalid_worker_output(self):
        for q in (b'bad',b'{"status":"SHADOW_PANEL_LOCALIZED","score":"secret"}',b'{"status":"bad"}'):
            with patch('builtins.print') as log:self.assertTrue(observe(self.sample,self.d,self.cfg,Mock(return_value=subprocess.CompletedProcess([],0,q,b''))))
            self.assertEqual(log.call_args.args[0],'CAPTURE_ADAPTIVE_SHADOW_UNAVAILABLE reason=WORKER_REJECTED')
