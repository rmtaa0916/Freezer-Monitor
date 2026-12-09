import unittest
from unittest.mock import patch

from live_frame_check import CaptureSession,ACTION,capture

class StreamProfileGuardTests(unittest.TestCase):
    def session(self,attribute=2):
        with patch('live_frame_check.ReadOnlySession.__init__',return_value=None):
            return CaptureSession(None,'123',video_attribute=attribute)

    def test_default_and_canary_each_allow_only_the_selected_profile_once(self):
        for attribute in (1,2):
            session=self.session(attribute)
            body={'params':{'did':'123','siid':7,'aiid':1,'in':[attribute]}}
            with patch('live_frame_check.Session._request',return_value={'code':0}) as send:
                for bad in ([3-attribute],[3],[True],[],[attribute,attribute]):
                    wrong={'params':dict(body['params'],**{'in':bad})}
                    with self.assertRaisesRegex(ValueError,'ACTION_NOT_ALLOWED'):
                        session._request('POST',ACTION,json_body=wrong)
                with self.assertRaisesRegex(ValueError,'ACTION_NOT_ALLOWED'):
                    session._request('GET',ACTION,json_body=body)
                self.assertEqual(session._request('POST',ACTION,json_body=body),{'code':0})
                self.assertFalse(send.call_args.kwargs['retry_on_401'])
                with self.assertRaisesRegex(ValueError,'ACTION_NOT_ALLOWED'):
                    session._request('POST',ACTION,json_body=body)
                send.assert_called_once()

    def test_bad_profile_cannot_reach_authentication(self):
        with patch('live_frame_check.AuthData.load') as auth:
            for attribute in (True,0,3,'1',None):
                with self.assertRaisesRegex(ValueError,'STREAM_ATTRIBUTE_REJECTED'):
                    capture({},'123',video_attribute=attribute)
            auth.assert_not_called()

    def test_default_remains_original_profile(self):
        with patch('live_frame_check.ReadOnlySession.__init__',return_value=None):
            session=CaptureSession(None,'123')
        self.assertEqual(session.video_attribute,2)
