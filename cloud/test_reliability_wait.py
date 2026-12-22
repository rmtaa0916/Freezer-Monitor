import datetime as dt
import unittest
from unittest.mock import patch
from calibration_capture import integrated_check_from_home_assistant
from ha_shadow import HomeAssistantFrameCache
from test_reliability_cache import payload
BASE=1797924000
DATA={"revision":1,"expected_device_id":"123","envelope":"synthetic","alignment_reference":"F09:fixture","previous_clock":None}
class WaitClockTests(unittest.TestCase):
    def run_case(self,arrival,expected):
        elapsed=[0.0]; c=HomeAssistantFrameCache(); old=c.latest; stored=[False]
        p=payload(1,BASE+arrival)
        def latest(now=None):
            if elapsed[0]>=arrival and not stored[0]:
                c.store(p,now=BASE+int(elapsed[0]));stored[0]=True
            return old(now=now)
        def sleep(x):elapsed[0]+=x
        clock=dt.datetime.fromtimestamp(BASE+arrival,dt.timezone(dt.timedelta(hours=8))).isoformat()
        diag={"clock_candidate":clock,"recognition":{"status":"ADVISORY_CANDIDATE","candidate":83,"validated":False}}
        with patch.object(c,"latest",side_effect=latest),patch("calibration_capture.reference_parts"),patch("calibration_capture.time.time",side_effect=lambda:BASE+elapsed[0]),patch("calibration_capture.time.monotonic",side_effect=lambda:elapsed[0]),patch("calibration_capture.time.sleep",side_effect=sleep),patch("calibration_capture.diagnose",return_value=diag),patch("segment_shadow.advisory",return_value=None):
            out=integrated_check_from_home_assistant(DATA,b"k",c,wait_seconds=20)
        self.assertEqual(out["status"],"INTEGRATED_CHECK_COMPLETE" if expected else "CAPTURE_FAILED")
        if expected:self.assertEqual(out["freshness"]["status"],"CLOCK_AGE_CANDIDATE_OK")
    def test_arrivals(self):
        for n in (8,10,11,15,20,21):
            with self.subTest(n=n):self.run_case(n,n<=20)
    def test_exact_miss_does_not_return_other_frame(self):
        c=HomeAssistantFrameCache();p=payload(1,BASE);c.store(p,now=BASE)
        with patch("calibration_capture.reference_parts"):
            result=integrated_check_from_home_assistant(dict(DATA,expected_fingerprint='a'*16),b"k",c,now=BASE,wait_seconds=20)
        self.assertEqual(result["status"],"CAPTURE_FAILED")
