import unittest
from hls_reuse_trial import wait_for_publication

class PublicationTest(unittest.TestCase):
    def run_case(self, codes, deadline=57):
        now=[0.]
        requests=[]
        calls=[]
        class Cancel:
            def is_set(self): return False
            def wait(self, seconds):
                now[0]+=seconds
                return False
        def get(url, *, monotonic, timeout):
            requests.append((url,now[0],timeout))
            now[0]+=.05
            status=next(codes)
            return {"https_status":status,"playlist_valid":status==200,"https_error":None}
        result=wait_for_publication("synthetic-playlist-identity",get=get,clock=lambda:now[0],
            cancel=Cancel(),deadline=deadline,observe=lambda *x:calls.append(x))
        self.assertTrue(all(r[0]=="synthetic-playlist-identity" for r in requests))
        return result,[r[1] for r in requests]
    def test_late_publication_same_url(self):
        self.assertEqual(self.run_case(iter((404,404,200))),("PLAYLIST_READY",[0,5,15]))
    def test_still_unpublished(self):
        self.assertEqual(self.run_case(iter((404,404,404,404))),("PLAYLIST_STILL_404",[0,5,15,27]))
    def test_no_retry_on_authorization_or_rate_limit(self):
        for s in (401,403,429):
            self.assertEqual(self.run_case(iter((s,))),("PUBLICATION_OTHER_RESPONSE",[0]))
    def test_expiry_stops_probe(self):
        self.assertEqual(self.run_case(iter((404,404)),deadline=12),("PUBLICATION_WINDOW_ENDED",[0,5]))
