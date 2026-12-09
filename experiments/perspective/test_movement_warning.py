import unittest
from movement_warning import State,step
class WarningTests(unittest.TestCase):
    def call(self,s,t,*,fresh=True,fp=None,located=True,old='ALIGNMENT_FAILED',distance=40):
        return step(s,timestamp=t,fingerprint=fp or str(t),fresh=fresh,old_alignment=old,adaptive={'status':'SHADOW_PANEL_LOCALIZED' if located else 'PANEL_UNCERTAIN','displacement_px':distance})
    def test_two_cycles_once(self):
        s,e=self.call(State(),1);self.assertIsNone(e)
        s,e=self.call(s,2);self.assertEqual(e,'WOULD_WARN_FRAMING_CHANGE_SUSPECTED')
        s,e=self.call(s,3);self.assertIsNone(e);self.assertTrue(s.incident_open)
    def test_stale_duplicate_and_reversed(self):
        s,_=self.call(State(),10)
        for kwargs in ({'fresh':False},{'fp':'10'}):self.assertEqual(self.call(s,11,**kwargs),(s,None))
        self.assertEqual(self.call(s,9),(s,None))
    def test_unavailable_not_movement(self):
        s,_=self.call(State(),1)
        s,e=self.call(s,2,located=False);self.assertIsNone(e);self.assertEqual(s.suspect_streak,0)
    def test_open_incident_survives_unavailable(self):
        s,_=self.call(State(),1);s,_=self.call(s,2)
        s,e=self.call(s,3,located=False);self.assertTrue(s.incident_open)
        s,e=self.call(s,4);self.assertIsNone(e)
    def test_stable_recovery_resets(self):
        s,_=self.call(State(),1);s,_=self.call(s,2)
        s,_=self.call(s,3,old='ALIGNMENT_OK',distance=0);self.assertFalse(s.incident_open)
        s,_=self.call(s,4);s,e=self.call(s,5);self.assertIsNotNone(e)
