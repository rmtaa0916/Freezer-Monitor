import unittest
from hls_transport_diagnostic import manifest_order_trial_arm,observe_initial_manifest
from live_frame_check import FrameDecodeError

class ManifestOrderABTests(unittest.TestCase):
    def probe(self,result):
        gets=[]
        def get(url,*,monotonic,timeout):
            gets.append((url,timeout))
            return result
        return gets,lambda:observe_initial_manifest('same-test-address',direct_get=get,clock=lambda:0.)
    def test_balanced_and_finite(self):
        start=1797688800
        arms=[manifest_order_trial_arm(start+i*300) for i in range(12)]
        self.assertEqual(arms.count('MANIFEST_FIRST'),6)
        self.assertEqual(arms.count('DECODER_FIRST'),6)
        self.assertIsNone(manifest_order_trial_arm(start-1))
        self.assertIsNone(manifest_order_trial_arm(start+3600))
    def test_404_and_valid_200_only_observed_once(self):
        for row in (dict(https_status=404),dict(https_status=200,playlist_valid=True)):
            gets,go=self.probe(row)
            go()
            self.assertEqual(gets,[('same-test-address',2.)])
    def test_auth_rate_and_redirect_abort(self):
        for status,reason in [(401,'UPSTREAM_ACCESS_REJECTED'),(403,'UPSTREAM_ACCESS_REJECTED'),
                              (429,'UPSTREAM_RATE_LIMIT'),(302,'STREAM_PROBE_FAILED')]:
            gets,go=self.probe(dict(https_status=status))
            with self.assertRaises(FrameDecodeError) as exc:go()
            self.assertEqual(exc.exception.reason,reason)
            self.assertEqual(len(gets),1)
    def test_bad_tls_and_invalid_playlist_abort(self):
        for row in (dict(https_error='TLS_ERROR'),dict(https_status=200,playlist_valid=False)):
            gets,go=self.probe(row)
            with self.assertRaises(FrameDecodeError):go()
            self.assertEqual(len(gets),1)
