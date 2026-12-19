import unittest
from hls_transport_diagnostic import provider_playlist_recovery, provider_wait_trial_arm
from live_frame_check import FrameDecodeError

class Wait15Tests(unittest.TestCase):
    def run_probe(self, arm, available=9, error=None):
        time=[0.]
        seen=[]
        def wait(t): time[0]+=t
        def get(url,*,monotonic,timeout):
            self.assertEqual(url,'one-original-url')
            self.assertLessEqual(timeout,2)
            seen.append(time[0])
            if error is not None: return dict(https_status=error,playlist_valid=False)
            ok=time[0]>=available
            return dict(https_status=200 if ok else 404,playlist_valid=ok)
        def run():
            provider_playlist_recovery('one-original-url',status_reader=lambda:'AVAILABLE',
                direct_get=get,clock=lambda:time[0],pause=wait,started=0,trial_arm=arm)
        return run,seen
    def test_control_does_not_wait_past_original_window(self):
        run,seen=self.run_probe('CONTROL')
        with self.assertRaises(FrameDecodeError): run()
        self.assertEqual(seen,[1.5,4.5])
    def test_extended_recovers_late_same_url(self):
        run,seen=self.run_probe('WAIT15')
        run()
        self.assertEqual(seen,[2.,5.,10.])
    def test_extended_is_bounded(self):
        run,seen=self.run_probe('WAIT15',100)
        with self.assertRaises(FrameDecodeError): run()
        self.assertEqual(seen,[2.,5.,10.,14.])
    def test_rejections_never_retry(self):
        for status in (401,403,429):
            run,seen=self.run_probe('WAIT15',error=status)
            with self.assertRaises(FrameDecodeError): run()
            self.assertEqual(seen,[2.])
    def test_trial_balanced_and_expires(self):
        s=1797681600
        arms=[provider_wait_trial_arm(s+300*i) for i in range(12)]
        self.assertEqual(arms.count('WAIT15'),6)
        self.assertEqual(arms.count('CONTROL'),6)
        self.assertIsNone(provider_wait_trial_arm(s-1))
        self.assertIsNone(provider_wait_trial_arm(s+3600))
