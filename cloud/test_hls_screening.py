"""F41 screening allocation, bounded readiness, fail-closed HTTP tests."""
import unittest
from unittest.mock import Mock
import hls_screening as s
from live_frame_check import FrameDecodeError

class ScreeningTests(unittest.TestCase):
    def test_balanced_finite_assignment(self):
        start=10000
        assigned=[s.assigned_arm(start,start+300*i)[1].name for i in range(60)]
        for arm in s.ARMS:self.assertEqual(assigned.count(arm.name),10)
        self.assertIsNone(s.assigned_arm(start,start-1))
        self.assertIsNone(s.assigned_arm(start,start+18000))
    def test_disabled_and_duplicate_claim(self):
        self.assertIsNone(s.claim({},now=10000))
        c={"FREEZER_HLS_SCREEN_ENABLED":"1","FREEZER_HLS_SCREEN_START_EPOCH":"98765"}
        self.assertIsNotNone(s.claim(c,now=98765))
        self.assertIsNone(s.claim(c,now=98765))
    def trial(self,arm,results,expiry=None):
        now=[0.];report={};calls=[]
        def get(url,*,monotonic,timeout,**kw):
            self.assertEqual(url,"fixture")
            self.assertLessEqual(timeout,2.)
            calls.append((now[0],kw))
            return results[min(len(calls)-1,len(results)-1)]
        def pause(t):now[0]+=t
        fn=lambda:s.observe("fixture",arm,expiry or {"expiration_state":"UNVERIFIED"},
                    python_get=get,httpx_get=get,clock=lambda:now[0],pause=pause,report=report)
        return fn,report,calls
    def test_late_success(self):
        fn,r,c=self.trial(s.ARMS[2],[{"https_status":404},{"https_status":404},
                                     {"https_status":200,"playlist_valid":True}])
        fn();self.assertTrue(r["http_positive"]);self.assertEqual(r["ready_ms"],5000)
        self.assertEqual(len(c),3)
    def test_delayed_initial_request(self):
        fn,r,c=self.trial(s.ARMS[1],[{"https_status":200,"playlist_valid":True}])
        fn();self.assertEqual(c[0][0],3)
    def test_expiry_and_security_abort(self):
        fn,r,c=self.trial(s.ARMS[2],[{"https_status":200,"playlist_valid":True}],
                          {"expiration_state":"READY","expiration_remaining_s":20})
        with self.assertRaises(FrameDecodeError):fn()
        self.assertEqual(c,[])
        for code in (401,403,429):
            fn,r,c=self.trial(s.ARMS[2],[{"https_status":code}])
            with self.assertRaises(FrameDecodeError):fn()
            self.assertEqual(len(c),1)
    def test_persistent_404_bounded(self):
        fn,r,c=self.trial(s.ARMS[2],[{"https_status":404}])
        with self.assertRaises(FrameDecodeError):fn()
        self.assertEqual(len(c),6);self.assertFalse(r["http_positive"])
    def test_revalidation_and_transport_error(self):
        fn,r,c=self.trial(s.ARMS[4],[{"https_status":200,"playlist_valid":True}])
        fn();self.assertTrue(c[0][1]["revalidate"])
        fn,r,c=self.trial(s.ARMS[3],[{"https_status":None,"https_error":"NETWORK_ERROR"}])
        with self.assertRaises(FrameDecodeError):fn()
        self.assertEqual(len(c),1)
