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
        for c in (self.cfg(n,360),self.cfg(n,901),self.cfg(n,-1),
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

if __name__=="__main__":
    unittest.main()
