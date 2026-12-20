import os
import time
import unittest
from unittest.mock import MagicMock, patch
import hls_reuse_trial as h

class OnDemandTest(unittest.TestCase):
    def cfg(self, now, deadline=600, **opts):
        return dict({
            "RENDER_SERVICE_ID":h.SERVICE_ID,"FREEZER_CALIBRATION_ENABLED":"1",
            "FREEZER_HLS_TRANSPORT_DIAGNOSTIC_ENABLED":"1",
            "FREEZER_ON_DEMAND_TRIAL_UNTIL_UTC":str(now+deadline),
        }, **opts)
    def test_valid_duration_and_staging_only(self):
        n=1800000000
        self.assertEqual(h.on_demand_until(self.cfg(n),n),n+600)
        for c in (self.cfg(n,360),self.cfg(n,1501),self.cfg(n,-1),
                  self.cfg(n,RENDER_SERVICE_ID="production"),{}):
            self.assertIsNone(h.on_demand_until(c,n))
        self.assertTrue(h.enabled(self.cfg(n),n))
        self.assertFalse(h.enabled(self.cfg(n,RENDER_SERVICE_ID="production"),n))
    def test_manual_start_one_owner_and_scheduler_precedence(self):
        n=1800000017
        t=h.Trial()
        lock=MagicMock()
        lock.acquire.return_value=True
        with patch.dict(os.environ,self.cfg(n),clear=True),patch.object(h.time,"time",return_value=n),patch.object(h,"CAPTURE_LOCK",lock),patch.object(h.threading,"Thread") as th,patch.object(h,"auth_request",return_value=({},"123",7,b"same")),patch.object(h,"event"):
            t.scheduled_seen_at=n-1
            t.request({},b"k")
            th.assert_not_called()
            t.scheduled_seen_at=n-21
            t.request({},b"k")
            th.assert_called_once()
            self.assertTrue(t.manual_consumed)
            t.request({},b"k")
            th.assert_called_once()
    def test_read_only_reports_failure_without_starting(self):
        t=h.Trial()
        t.current=dict(scope=b"same",end=time.time()+60,startup_failed=True)
        with patch.object(h,"auth_request",return_value=({},"123",7,b"same")),patch.object(h.threading,"Thread") as th:
            self.assertEqual(t.sample_only({},b"k")["status"],"STARTUP_FAILED")
            th.assert_not_called()

class RetryLoopTest(unittest.TestCase):
    def run_case(self, sequence, manual=True, remaining=1400):
        t=h.Trial()
        t.cancel=MagicMock()
        t.cancel.is_set.return_value=False
        t.cancel.wait.return_value=False
        lock=MagicMock()
        rec=dict(slot=1,mode="REUSE",end=time.time()+remaining,manual=manual)
        with patch.object(h,"CAPTURE_LOCK",lock),patch.object(t,"_attempt",side_effect=sequence) as p,patch.object(h,"event"):
            t._own(rec,{},"123")
        lock.release.assert_called_once()
        return p.call_count,[x.args[0] for x in t.cancel.wait.call_args_list]
    def fail(self, cleanup="STOP_CONFIRMED", http=404):
        return dict(first_frame_success=False,start_requests=1,cleanup=cleanup,
               reason="HTTP_404_BEFORE_FIRST_FRAME",initial_playlist_status=http)
    def test_bounded_retry_cap(self):
        self.assertEqual(self.run_case([self.fail()]*3),(3,[240,240]))
    def test_stop_on_first_frame_even_if_hold_fails(self):
        got=dict(self.fail(),first_frame_success=True,continuity_pass=False)
        self.assertEqual(self.run_case([self.fail(),got]),(2,[240]))
    def test_no_retry_if_unclean_wrong_http_no_time_or_legacy(self):
        for fail,kwargs in [(self.fail(cleanup="STOP_FAILED"),{}),(self.fail(http=403),{}),
                              (self.fail(),dict(remaining=410)),(self.fail(),dict(manual=False))]:
            self.assertEqual(self.run_case([fail],**kwargs),(1,[]))

if __name__=="__main__":
    unittest.main()
