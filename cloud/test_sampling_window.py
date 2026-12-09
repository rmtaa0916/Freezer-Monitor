import unittest
from sampling_window import sampling_mode
class SamplingWindowTests(unittest.TestCase):
    def setUp(self):
        self.start=1796803200
        self.cfg={"FREEZER_SAMPLING_EXPERIMENT":"staggered","FREEZER_SAMPLING_START_UTC":str(self.start),"FREEZER_SAMPLING_END_UTC":str(self.start+900)}
    def test_default_and_boundaries(self):
        self.assertEqual(sampling_mode({},self.start),"fixed")
        for t,m in ((self.start-1,"fixed"),(self.start,"staggered"),(self.start+899,"staggered"),(self.start+900,"fixed")):
            self.assertEqual(sampling_mode(self.cfg,t),m)
    def test_invalid_config(self):
        for end in (str(self.start+901),str(self.start),"-1","invalid","",None):
            self.assertEqual(sampling_mode(dict(self.cfg,FREEZER_SAMPLING_END_UTC=end),self.start),"fixed")
        self.assertEqual(sampling_mode(dict(self.cfg,FREEZER_SAMPLING_EXPERIMENT="unknown"),self.start),"fixed")
    def test_invalid_time(self):
        for t in (True,None,float("nan"),float("inf"),str(self.start)):
            self.assertEqual(sampling_mode(self.cfg,t),"fixed")
