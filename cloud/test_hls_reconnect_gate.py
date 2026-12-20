import unittest
from hls_reuse_trial import reconnect_allowed
class ReconnectGateTest(unittest.TestCase):
    def test_only_after_healthy_eof_confirmed_cleanup_and_lower_bound(self):
        record={"paired_state_probe":True,"started_mono":50,"end":1000}
        good={"first_frame_success":True,"reason":"DECODER_EOF","cleanup":"STOP_CONFIRMED"}
        self.assertTrue(reconnect_allowed(record,good,1,345,500))
        for option in ({"first_frame_success":False},{"reason":"SAFE_WINDOW_OR_BUFFERED"},{"cleanup":"STOP_FAILED"}):
            self.assertFalse(reconnect_allowed(record,{**good,**option},1,345,500))
        self.assertFalse(reconnect_allowed(record,good,2,345,500))
        self.assertFalse(reconnect_allowed(record,good,1,289,500))
        self.assertFalse(reconnect_allowed(record,good,1,345,911))
