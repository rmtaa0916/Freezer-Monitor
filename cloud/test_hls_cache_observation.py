import unittest
from secure_hls_origin import cache_observation

class CacheObservationTests(unittest.TestCase):
    def test_age_and_two_cache_hops(self):
        self.assertEqual(cache_observation('0','inner; hit, outer; fwd=miss; fwd-status=404'),(0,'MIXED'))
        self.assertEqual(cache_observation('12','edge; hit=?1'),(12,'HIT'))
        self.assertEqual(cache_observation(None,'edge; fwd=uri-miss; fwd-status=404'),(None,'FORWARDED'))

    def test_header_values_never_escape_parser(self):
        for h in ('edge; detail="x;hit, y;fwd=miss"','edge; hit=?0','edge; hit; fwd=miss','edge; detail="unterminated','x'*1025):
            self.assertEqual(cache_observation('bad-token',h),(None,'UNKNOWN'))

    def test_conservative_numeric_allowlist(self):
        self.assertEqual(cache_observation('2147483648',None),(2147483648,'UNKNOWN'))
        for value in ('2147483649','-1','12, 14','secret', '１'):
            self.assertEqual(cache_observation(value,None),(None,'UNKNOWN'))
