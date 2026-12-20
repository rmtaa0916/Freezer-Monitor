import unittest
from unittest.mock import patch
from hls_transport_diagnostic import TransportSession, ACTION

class PreResetTest(unittest.TestCase):
    def test_one_stop_before_one_start_and_one_cleanup(self):
        s=TransportSession.__new__(TransportSession)
        s.did="123"; s.identity_pinned=True; s.started=False; s.stop_attempted=False
        s.video_attribute=2; s.pre_reset_enabled=True
        s.pre_reset_sent=False; s.pre_reset_confirmed=False
        stop={"params":{"did":s.did,"siid":7,"aiid":2,"in":[]}}
        start={"params":{"did":s.did,"siid":7,"aiid":1,"in":[2]}}
        with patch("hls_transport_diagnostic.Session._request",return_value={}) as upstream:
            with self.assertRaises(ValueError):s._request("POST",ACTION,json_body=start)
            s._request("POST",ACTION,json_body=stop)
            with self.assertRaises(ValueError):s._request("POST",ACTION,json_body=stop)
            with self.assertRaises(ValueError):s._request("POST",ACTION,json_body=start)
            s.pre_reset_confirmed=True
            s._request("POST",ACTION,json_body=start)
            with self.assertRaises(ValueError):s._request("POST",ACTION,json_body=start)
            s._request("POST",ACTION,json_body=stop)
            with self.assertRaises(ValueError):s._request("POST",ACTION,json_body=stop)
            self.assertEqual([x.kwargs["json_body"] for x in upstream.call_args_list],[stop,start,stop])
