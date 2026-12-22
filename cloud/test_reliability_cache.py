import base64,hashlib,unittest
from ha_shadow import HomeAssistantFrameCache
def payload(i,t):
    jpeg=b'\xff\xd8fixture'+str(i).encode()+b'\xff\xd9'
    return {'captured_at':t,'fingerprint':hashlib.sha256(jpeg).hexdigest()[:16],
            'image_b64':base64.b64encode(jpeg).decode()}
class ExactFrameTests(unittest.TestCase):
    def test_exact_not_latest_and_bounded(self):
        c=HomeAssistantFrameCache()
        p=[payload(i,1000+i) for i in range(5)]
        for i,d in enumerate(p): c.store(d,now=1000+i)
        self.assertIsNone(c.by_fingerprint(p[0]['fingerprint'],now=1004))
        self.assertEqual(c.by_fingerprint(p[1]['fingerprint'],now=1004)['fingerprint'],p[1]['fingerprint'])
        self.assertEqual(c.latest(now=1004)['fingerprint'],p[4]['fingerprint'])
        self.assertIsNone(c.by_fingerprint('unknown',now=1004))
        self.assertIsNone(c.by_fingerprint(p[1]['fingerprint'],now=1122))
        self.assertIsNone(c.by_fingerprint(p[4]['fingerprint'],now=993))
