import json
import unittest
from datetime import datetime
from monitor_readiness import freshness_candidate,session_readiness
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE

class ReadinessTests(unittest.TestCase):
    def test_freshness_and_replay(self):
        stamp="2026-12-08T01:08:44+08:00"
        t=datetime.fromisoformat(stamp).timestamp()
        self.assertEqual(freshness_candidate(stamp,t,t+12)["status"],"CLOCK_AGE_CANDIDATE_OK")
        self.assertEqual(freshness_candidate(stamp,t,t+12,stamp)["status"],"CLOCK_NOT_ADVANCING")
        self.assertEqual(freshness_candidate(stamp,t+200,t+210)["status"],"CLOCK_STALE")
        self.assertEqual(freshness_candidate(stamp,t-50,t-20)["status"],"CLOCK_IN_FUTURE")
        self.assertEqual(freshness_candidate(stamp,None,None)["status"],"SAVED_SAMPLE_ONLY")
        self.assertFalse(freshness_candidate(stamp,t,t+12)["verified"])
    def test_invalid_clock(self):
        for value in (None,"bad","2026-12-08T01:08:44+00:00"):
            self.assertEqual(freshness_candidate(value,1000,1010)["status"],"CLOCK_UNREADABLE_OR_INVALID")
    def test_session_due_and_expiry(self):
        key=b"k"*32
        data={"revision":1,"envelope":seal(json.dumps({"region":"sg","obtained_at":1000,"expires_in":1000}).encode(),key,SESSION_SCOPE,1)}
        self.assertEqual(session_readiness(data,key,1600)["renewal_due_in_seconds"],100)
        self.assertEqual(session_readiness(data,key,1700)["status"],"RENEWAL_DUE")
        self.assertEqual(session_readiness(data,key,2000)["status"],"SESSION_EXPIRED")
        self.assertFalse(session_readiness(data,key,1700)["renewal_performed"])
        self.assertEqual(session_readiness(data,b"x"*32,1700)["status"],"SESSION_STATUS_UNAVAILABLE")
