import unittest
from ha_hls_reuse import WorkingLinkLease
from unittest.mock import Mock

class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.t=1000
        self.starts=[]
        self.requests=[]
        self.stops=[]
        self.results=[]
        def refresh():
            u="signed-secret-"+str(len(self.starts)+1);self.starts.append(u);return u
        def cap(url,now=None):
            self.requests.append(url)
            r=self.results.pop(0)
            if isinstance(r,BaseException):raise r
            return 1,r
        self.refresh=refresh;self.cap=cap
        self.stop=Mock(side_effect=lambda:self.stops.append(1))
        self.lease=WorkingLinkLease(refresh,cap,self.stop,pause=lambda _:None,monotonic=lambda:self.t)
    def advance(self,s=60):self.t+=s
    def get(self):return self.lease.capture()[1]
    def test_five_captures_same_session_then_stop_within_age_cap(self):
        self.results=[b'a',b'b',b'c',b'd',b'e',b'f']
        self.assertEqual(self.get(),b'a')
        self.advance(58)
        for expected in [b'b',b'c',b'd']:
            self.assertEqual(self.get(),expected);self.advance(60)
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),0)
        # Age 238s: the fourth reuse is within the existing 240s cap.
        self.assertEqual(self.get(),b'e')
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1']*5)
        self.assertEqual(self.get(),b'f');self.assertEqual(len(self.starts),2)

    def test_fourth_reuse_at_exact_age_cap_starts_new_session(self):
        self.results=[b'a',b'b',b'c',b'd',b'e']
        for expected in [b'a',b'b',b'c',b'd']:
            self.assertEqual(self.get(),expected);self.advance(60)
        self.assertEqual(len(self.stops),0)
        self.assertEqual(self.get(),b'e')
        self.assertEqual(self.requests,['signed-secret-1']*4+['signed-secret-2'])
        self.assertEqual(len(self.stops),1)

    def test_fourth_reuse_404_requires_confirmed_stop_before_fallback(self):
        self.results=[b'a',b'b',b'c',b'd',ValueError('HA_HLS_UPSTREAM_404'),b'e']
        self.get();self.advance(58)
        for _ in range(3):
            self.get();self.advance(60)
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.get(),b'e')
        self.assertEqual(len(self.starts),2)

    def test_expired_age_stops_before_new_start(self):
        self.results=[b'a',b'b']
        self.get();self.advance(240);self.get()
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-2'])
    def test_reuse_duplicate_stops_before_cold_fallback(self):
        self.results=[b'a',b'a',b'b'];self.get();self.advance();self.assertEqual(self.get(),b'b')
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-1','signed-secret-2'])
        self.assertEqual(len(self.stops),1)
    def test_reuse_404_stops_then_cold_fallback(self):
        self.results=[b'a',ValueError('HA_HLS_UPSTREAM_404'),b'b'];self.get();self.advance();self.assertEqual(self.get(),b'b')
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
    def test_stop_failure_blocks_new_start_until_confirmed(self):
        self.results=[b'a',ValueError('HA_HLS_UPSTREAM_404'),b'b'];self.get();self.advance()
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.get(),b'b');self.assertEqual(len(self.starts),2)
    def test_other_reuse_error_stops_without_extra_start(self):
        self.results=[b'a',TimeoutError()];self.get();self.advance()
        with self.assertRaises(TimeoutError):self.get()
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),1)
    def test_cold_retry_policy_same_as_original(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*3+[b'a'];self.assertEqual(self.get(),b'a')
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1']*2+['signed-secret-2']*2)
    def test_cold_all_404_cleans_both_sessions(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*4
        with self.assertRaisesRegex(ValueError,'HA_HLS_UPSTREAM_404'):self.get()
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),2);self.assertIsNone(self.lease.url)
    def test_graceful_close_idempotent(self):
        self.results=[b'a'];self.get();self.lease.close();self.lease.close()
        self.assertEqual(len(self.stops),1);self.assertIsNone(self.lease.url)
    def test_stop_first_raises_no_next_start(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*2
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.assertTrue(self.lease.stop_pending)
if __name__=='__main__':unittest.main()
