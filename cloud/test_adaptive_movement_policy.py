import json,unittest
from adaptive_movement_policy import State,step,restore,snapshot
P='a'*64
class Tests(unittest.TestCase):
    def run_step(self,s,t,dist=50,**kwargs):
        args=dict(profile_set=P,receipt_time=t+15,camera_time=t,fingerprint='%016x'%t,fresh=True,adaptive={'status':'SHADOW_PANEL_LOCALIZED','displacement_px':dist})
        args.update(kwargs);return step(s,**args)
    def test_open_once_recover_twice(self):
        s,e=self.run_step(State(P),1000);self.assertIsNone(e)
        s,e=self.run_step(s,1300);self.assertEqual(e,'WOULD_WARN_FRAMING_CHANGE_SUSPECTED')
        s,e=self.run_step(s,1600);self.assertIsNone(e)
        s,e=self.run_step(s,1900,0);self.assertTrue(s.incident_open);self.assertIsNone(e)
        s,e=self.run_step(s,2200,0);self.assertEqual(e,'WOULD_REPORT_FRAMING_STABLE');self.assertFalse(s.incident_open)
    def test_gap_cannot_confirm(self):
        s,_=self.run_step(State(P),1000)
        s,e=self.run_step(s,2000);self.assertEqual(s.suspect,1);self.assertIsNone(e)
        self.assertEqual(self.run_step(s,2001),(s,None))
    def test_stale_repeat_wrong_profile(self):
        s,_=self.run_step(State(P),1000);s,_=self.run_step(s,1300)
        for kw in ({'fresh':False},{'receipt_time':2000},{'fingerprint':'%016x'%1000},{'profile_set':'b'*64}):
            self.assertEqual(self.run_step(s,1600,**kw),(s,None))
    def test_unavailable_keeps_incident(self):
        s,_=self.run_step(State(P),1000);s,_=self.run_step(s,1300)
        s,e=self.run_step(s,1600,adaptive={'status':'PANEL_UNCERTAIN'});self.assertTrue(s.incident_open);self.assertIsNone(e)
        s,e=self.run_step(s,1900);self.assertIsNone(e)
    def test_serialization_and_bad_state(self):
        s,_=self.run_step(State(P),1000)
        self.assertEqual(restore(json.loads(json.dumps(snapshot(s)))),s)
        with self.assertRaises(ValueError):restore(dict(snapshot(s),suspect=100))
    def test_hysteresis(self):
        s,_=self.run_step(State(P),1000)
        s,e=self.run_step(s,1300,20);self.assertEqual(s.suspect,0);self.assertIsNone(e)
