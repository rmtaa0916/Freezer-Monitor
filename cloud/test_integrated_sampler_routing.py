import unittest,os,time,json
from unittest.mock import patch
import numpy as np
from calibration_capture import integrated_check
from live_frame_check import extract_calibration_frames,extract_staggered_calibration_frames,CAPTURE_LOCK,FrameDecodeError
from panel_alignment import make_reference,WIDTH,HEIGHT
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
class IntegratedSamplerRoutingTests(unittest.TestCase):
    def setUp(self):
        self.key=b'k'*32
        now=int(time.time())
        self.cfg={'FREEZER_SAMPLING_EXPERIMENT':'staggered','FREEZER_SAMPLING_START_UTC':str(now-5),'FREEZER_SAMPLING_END_UTC':str(now+600)}
        self.data={'revision':1,'expected_device_id':'123',
                   'envelope':seal(json.dumps({'region':'sg','obtained_at':now,'expires_in':3600}).encode(),self.key,SESSION_SCOPE,1),
                   'alignment_reference':make_reference(np.random.default_rng(38).integers(0,256,WIDTH*HEIGHT,dtype=np.uint8).tobytes()),'previous_clock':None}
        self.frame=b'\xff\xd8test\xff\xd9'
    def route(self,config,expected,retry=False):
        calls=[]
        def capture(*args,decoder):
            self.assertTrue(CAPTURE_LOCK.locked())
            self.assertIs(decoder,expected)
            calls.append(decoder)
            if retry and len(calls)==1:
                error=FrameDecodeError('UPSTREAM_NOT_FOUND')
                error.cleanup_confirmed=True
                raise error
            return self.frame
        with patch.dict(os.environ,config,clear=True),patch('calibration_capture.capture',side_effect=capture),patch('calibration_capture.time.sleep'),patch('calibration_capture.diagnose',return_value={'status':'CALIBRATION_ONLY','clock_candidate':None}):
            r=integrated_check(dict(self.data,include_snapshot=True),self.key)
        self.assertEqual(r['status'],'INTEGRATED_CHECK_COMPLETE')
        self.assertFalse(r['fresh_frame_verified'])
        self.assertEqual(len(calls),2 if retry else 1)
        self.assertFalse(CAPTURE_LOCK.locked())
    def test_default_fixed(self):
        self.route({},extract_calibration_frames)
    def test_opt_in_staggered(self):
        self.route(self.cfg,extract_staggered_calibration_frames)
    def test_expired_fixed(self):
        self.route(dict(self.cfg,FREEZER_SAMPLING_END_UTC=str(int(time.time())-1)),extract_calibration_frames)
    def test_same_mode_across_existing_retry(self):
        self.route(self.cfg,extract_staggered_calibration_frames,True)
