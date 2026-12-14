"""F14 bounded readiness: no network or camera actions."""
import unittest
import hls_transport_diagnostic as h

class LateReadiness(unittest.TestCase):
    def check(self, statuses, enabled=True, elapsed=0):
        clock=[0.0]; reads=[]; decodes=[]
        url="https://example.invalid/private.m3u8"
        def get(address, **kwargs):
            self.assertEqual(address,url)
            status=statuses[min(len(reads),len(statuses)-1)]
            reads.append(status)
            clock[0]+=elapsed
            return dict(https_status=status,https_error=None,playlist_valid=status==200)
        def sleep(seconds):clock[0]+=seconds
        def decode(address,**kwargs):
            self.assertEqual(address,url);decodes.append(address)
            return b"\xff\xd8frame\xff\xd9"
        result={}
        h._compare_same_url(url,2,result,monotonic=lambda:clock[0],
            direct_get=get,decoder=decode,sleeper=sleep,
            readiness_retry=True,transient_retry=True,late_readiness=enabled)
        self.assertEqual(len(decodes),1)
        self.assertEqual(result["playlist_readiness_attempts"],len(reads))
        return result

    def test_fourth_probe_recovers(self):
        r=self.check([404,404,404,200])
        self.assertTrue(r["playlist_valid"])
        self.assertEqual(r["playlist_readiness_attempts"],4)
        self.assertEqual(r["playlist_readiness_elapsed_ms"],7500)
        self.assertEqual(h.integrated_transport_evidence(r)["playlist_readiness_attempts"],4)

    def test_default_unchanged(self):
        self.assertEqual(self.check([404,404,404,200],False)["playlist_readiness_attempts"],3)

    def test_terminal_and_budget_guards(self):
        self.assertEqual(self.check([404,404,503,200])["playlist_readiness_attempts"],3)
        self.assertEqual(self.check([404,403,200])["playlist_readiness_attempts"],2)
        r=self.check([404,404,404,200],elapsed=2)
        self.assertLess(r["playlist_readiness_attempts"],4)
        self.assertLessEqual(r["playlist_readiness_elapsed_ms"],12000)
