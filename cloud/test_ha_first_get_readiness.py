import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ha_hls_reuse import WorkingLinkLease
import ha_capture_trace as trace

class FirstGetTests(unittest.TestCase):
    def setUp(self):
        self.t=1000
        self.calls=[]
        self.seq=0
        self.fail=False
        self.cancel=False
        self.stopping_error=False
    def pause(self,n):
        self.t+=n
    def start(self):
        self.calls.append(("start",self.t))
        return "https://sg1.livestreaming.io.mi.com/private-signed-value"
    def stop(self):
        self.calls.append(("stop",self.t))
        if self.stopping_error:raise ValueError("stop error")
    def get(self,url,now=None):
        self.calls.append(("get",self.t))
        if self.fail:
            e=ValueError("HA_HLS_UPSTREAM_404");e.hls_kind="initial_playlist";raise e
        self.seq+=1
        return 1,bytes([self.seq])
    def make(self,first=0,**options):
        with patch("ha_hls_reuse.secrets.randbelow",return_value=first):
            return WorkingLinkLease(self.start,self.get,self.stop,pause=self.pause,
                monotonic=lambda:self.t,cold_policy="initial404_cooldown10",
                first_get_policy="paired_5_15",cancelled=lambda:self.cancel,**options)
    def test_pair_alternates_and_warm_unchanged(self):
        l=self.make()
        l.capture();self.assertEqual(self.calls,[("start",1000),("get",1005)])
        self.t+=60;l.capture();self.assertEqual(self.calls[-1],("get",1065))
        l.close();l.capture()
        self.assertEqual(self.calls[-2:],[("start",1065),("get",1080)])
        l.close();l.capture();self.assertEqual(self.calls[-1],("get",1085))
    def test_other_initial_arm(self):
        l=self.make(1);l.capture()
        self.assertEqual(self.calls,[("start",1000),("get",1015)])
    def test_no_early_get_retry_same_arm_confirmed_stop(self):
        l=self.make(1);self.fail=True
        with self.assertRaisesRegex(ValueError,"HA_HLS_UPSTREAM_404"):
            l.capture(cycle_deadline=1100)
        self.assertEqual(self.calls,[("start",1000),("get",1015),("stop",1015),("start",1025),("get",1040),("stop",1040)])
    def test_retry_admission_keeps_budget_common(self):
        l=self.make(1);self.fail=True
        with self.assertRaisesRegex(ValueError,"HA_HLS_RETRY_DEFERRED"):
            l.capture(cycle_deadline=1059)
        self.assertEqual(self.calls,[("start",1000),("get",1015),("stop",1015)])
    def test_stop_failure_never_restarts(self):
        l=self.make();self.fail=True;self.stopping_error=True
        with self.assertRaisesRegex(ValueError,"stop error"):l.capture(cycle_deadline=1100)
        with self.assertRaisesRegex(ValueError,"stop error"):l.capture(cycle_deadline=1100)
        self.assertEqual(sum(x[0]=="start" for x in self.calls),1)
    def test_cancellation_during_delay_cleans_session(self):
        l=self.make(1)
        def pause(n):
            self.t+=n
            if self.t>=1001:self.cancel=True
        l.pause=pause
        with self.assertRaises(InterruptedError):l.capture()
        self.assertEqual([x[0] for x in self.calls],["start","stop"])
    def test_policy_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"REQUIRES_CONTROLLED"):
            WorkingLinkLease(self.start,self.get,self.stop,first_get_policy="paired_5_15")
    def test_trace_survives_sanitizer_and_no_secrets(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"trace.jsonl"
            with trace.cycle(path=path,enabled=True):
                self.make(1).capture()
            raw=path.read_text()
            self.assertNotIn("private-signed-value",raw)
            cycles=list(trace.iter_cycles(path))
            rows=[e for c in cycles for e in c["events"] if e["stage"]=="cold_ready"]
            self.assertEqual(rows[0]["ready_delay_ms"],15000)
            self.assertEqual(rows[0]["session_attempt"],1)
