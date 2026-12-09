import unittest
from staggered_sampling_shadow import fixture_timestamps,coverage,TARGET
class StaggeredTests(unittest.TestCase):
    def test_real_ffmpeg_frame_times(self):
        for fps in (10,15,20,25,30):
            a=fixture_timestamps(fps,True)
            self.assertEqual(a[0],0)
            for x,t in zip(a,TARGET):
                self.assertGreaterEqual(x+1e-6,t)
                self.assertLessEqual(x-t,1/fps+1e-5)
            self.assertLess(a[-1],2)
            self.assertNotAlmostEqual(a[1]-a[0],a[2]-a[1])
    def test_1hz_alias_example(self):
        self.assertGreater(coverage([0,.4,1.75],1,.35)['at_least_one'],coverage([0,1,2],1,.35)['at_least_one'])
    def test_invalid_rate(self):
        for fps in (0,100,True,'15'):
            with self.assertRaises(ValueError):fixture_timestamps(fps,True)
    def test_no_guarantee_for_arbitrary_phase(self):
        for times in ([0,1,2],[0,.4,1.75]):
            r=coverage(times,.2,.4)
            self.assertTrue(0<=r['at_least_two']<=r['at_least_one']<=1)
