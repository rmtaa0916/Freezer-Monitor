import json
import unittest
from alexa_source_contract import classify_alexa_response, classify_evidence_digest, classify_snapshot_evidence

NOW = 1797088200
HOSTS = ('stream.example.invalid', 'still.example.invalid')
R90 = 'b373b32e091841e15a955bb1c9e7b8d958276deb99c376b1e4a625155c030df2'


class ContractTests(unittest.TestCase):
    def fixture(self):
        return {'code': 0, 'did': '123', 'siid': 8, 'aiid': 1,
                'out': ['rtsps://stream.example.invalid/path?fixture=private',
                        'http://still.example.invalid/path?fixture=private', (NOW + 300)*1000]}

    def check(self, v=None, **kw):
        return classify_alexa_response(self.fixture() if v is None else v, '123', now=NOW, **kw)

    def test_epoch_ms_and_http(self):
        r = self.check(allowed_hosts=HOSTS)
        self.assertEqual(r['expiration_seconds'], 300)
        self.assertEqual(r['snapshot'], 'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED')
        self.assertEqual(r['stream'], 'RTSPS_ADDRESS_PRESENT')
        self.assertFalse(r['usable_capture_verified'])
        self.assertFalse(r['fresh_frame_verified'])
        self.assertFalse(r['monitoring_enabled'])
        for secret in ('private', 'example.invalid', str((NOW+300)*1000)):
            self.assertNotIn(secret, json.dumps(r))

    def test_default_deny(self):
        self.assertEqual(self.check()['snapshot'], 'HOST_NOT_ALLOWLISTED')

    def test_https(self):
        v = self.fixture(); v['out'][1] = 'https://still.example.invalid:443/path'
        self.assertEqual(self.check(v, allowed_hosts=HOSTS)['snapshot'], 'HTTPS_ADDRESS_PRESENT')

    def test_host_and_url_rejections(self):
        for url in ('http://still.example.invalid.evil.invalid/path', 'http://127.0.0.1/x',
                    'http://[::1]/x', 'http://still.example.invalid:8080/x',
                    'http://still.example.invalid./x', 'http://still.example.invalid/x#frag',
                    'file:///tmp/x', 'http://still.example.invalid\\evil/x',
                    'http://still.example.invalid\n/x', 'http://still%2eexample.invalid/x'):
            with self.subTest(url=url):
                v = self.fixture(); v['out'][1] = url
                self.assertIn(self.check(v, allowed_hosts=HOSTS)['snapshot'], ('INVALID', 'HOST_NOT_ALLOWLISTED'))

    def test_userinfo(self):
        v = self.fixture(); v['out'][1] = 'http://user:secret@still.example.invalid/x'
        r = self.check(v, allowed_hosts=HOSTS)
        self.assertEqual(r['snapshot'], 'AUTH_IN_URL_REVIEW_REQUIRED')
        self.assertNotIn('secret', json.dumps(r))

    def test_invalid_allowlist(self):
        for h in ('still.example.invalid', ('*.example.invalid',), ('127.0.0.1',)):
            self.assertEqual(self.check(allowed_hosts=h)['status'], 'HOST_ALLOWLIST_INVALID')

    def test_expiry_limits(self):
        for expiry in (True, 0, -1, 3601, '300', NOW*1000, (NOW-1)*1000, (NOW+3601)*1000, NOW*1000+999):
            v = self.fixture(); v['out'][2] = expiry
            self.assertEqual(self.check(v)['status'], 'EXPIRATION_INVALID')
        for expiry in (1, 3600, NOW+300, (NOW+300)*1000):
            v = self.fixture(); v['out'][2] = expiry
            self.assertEqual(self.check(v)['status'], 'RESPONSE_CLASSIFIED')

    def test_tagged_values(self):
        v = self.fixture(); a,b,c = v['out']
        v['out'] = [{'piid':8,'value':c},{'piid':6,'value':a},{'piid':7,'value':b}]
        self.assertEqual(self.check(v, allowed_hosts=HOSTS)['expiration_seconds'], 300)
        v['out'][2]['piid'] = 6
        self.assertEqual(self.check(v)['status'], 'RESPONSE_SHAPE_REVIEW_REQUIRED')

    def test_identity_and_action(self):
        for key,value,status in [('did','124','TARGET_IDENTITY_MISMATCH'),('siid',7,'ACTION_ID_MISMATCH'),('aiid',True,'ACTION_ID_MISMATCH'),('code',1,'ACTION_REJECTED')]:
            v = self.fixture(); v[key] = value
            self.assertEqual(self.check(v)['status'], status)

    def test_r90_digest_only(self):
        r = classify_evidence_digest(R90)
        self.assertEqual(r['status'], 'NON_CAMERA_PLACEHOLDER_IMAGE')
        self.assertFalse(r['usable_capture_verified'])
        self.assertFalse(r['fresh_frame_verified'])
        self.assertIsNone(r['reading'])

    def test_unknown_never_verified(self):
        for raw in (b'synthetic placeholder', b'synthetic panel', b'\x89PNG\r\n\x1a\n'):
            r = classify_snapshot_evidence(raw)
            self.assertEqual(r['status'], 'CAMERA_CONTENT_UNVERIFIED')
            self.assertFalse(r['usable_capture_verified'])
            self.assertFalse(r['fresh_frame_verified'])
            self.assertIsNone(r['reading'])
        self.assertEqual(classify_snapshot_evidence(b'')['status'], 'EVIDENCE_DIGEST_INVALID')


if __name__ == '__main__':
    unittest.main()
