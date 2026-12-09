import base64,hashlib,json,subprocess,time,unittest
from unittest.mock import Mock,patch
from adaptive_live_shadow import observe
from adaptive_profiles import load_profiles
class Tests(unittest.TestCase):
    def test_inline_hash_and_decode(self):
        try:import cv2,numpy as np
        except ImportError:self.skipTest('OpenCV not present in legacy venv; system test also required')
        a=np.full((360,640),100,np.uint8);ok,jpg=cv2.imencode('.jpg',a);self.assertTrue(ok)
        b=jpg.tobytes();e={'jpeg_b64':base64.b64encode(b).decode(),'sha256':hashlib.sha256(b).hexdigest()}
        self.assertEqual(load_profiles(json.dumps([e]))[0].shape,(360,640))
        with self.assertRaises(ValueError):load_profiles(json.dumps([dict(e,sha256='0'*64)]))
    def test_inline_window_and_private_transfer(self):
        d={'alignment':{'status':'ALIGNMENT_FAILED'}};sample=b'\xff\xd8x\xff\xd9'
        cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_REFERENCE_JPEG_B64':'YWJj','FREEZER_ADAPTIVE_REFERENCE_SHA256':'a'*64,'FREEZER_ADAPTIVE_START_UTC':'1796817000','FREEZER_ADAPTIVE_END_UTC':'1796817900'}
        run=Mock(return_value=subprocess.CompletedProcess([],0,b'{"status":"PANEL_UNCERTAIN"}',b''))
        with patch('adaptive_live_shadow.time.time',return_value=1796816999):self.assertFalse(observe(sample,d,cfg,run))
        with patch('adaptive_live_shadow.time.time',return_value=1796817900):self.assertFalse(observe(sample,d,cfg,run))
        run.assert_not_called()
        with patch('adaptive_live_shadow.time.time',return_value=1796817001),patch('builtins.print') as log:
            self.assertTrue(observe(sample,d,cfg,run))
        args,kw=run.call_args
        self.assertNotIn('YWJj',str(args));self.assertNotIn('YWJj',str(kw['env']));self.assertNotIn('YWJj',log.call_args.args[0])
        self.assertEqual(json.loads(kw['input'].split(b'\n',1)[0])[0]['jpeg_b64'],'YWJj')
    def test_no_inline_when_conflicting_config(self):
        cfg={'FREEZER_ADAPTIVE_SHADOW':'1','FREEZER_ADAPTIVE_PROFILE_MANIFEST':'[]','FREEZER_ADAPTIVE_REFERENCE_JPEG_B64':'YWJj','FREEZER_ADAPTIVE_REFERENCE_SHA256':'a'*64}
        run=Mock()
        self.assertFalse(observe(b'\xff\xd8x\xff\xd9',{'alignment':{'status':'ALIGNMENT_FAILED'}},cfg,run))
        run.assert_not_called()
