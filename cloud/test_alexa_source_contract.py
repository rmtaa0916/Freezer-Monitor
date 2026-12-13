import json
import unittest
from alexa_source_contract import classify_alexa_response


class ContractTests(unittest.TestCase):
    def fixture(self):
        return {'code': 0, 'did': '123', 'siid': 8, 'aiid': 1,
                'out': ['rtsps://example.invalid/test?fixture=private',
                        'https://example.invalid/still?fixture=private', 3600]}

    def check(self, result=None, did='123'):
        return classify_alexa_response(self.fixture() if result is None else result, did)

    def test_valid_shape_no_addresses(self):
        r = self.check()
        self.assertEqual(r['stream'], 'RTSPS_ADDRESS_PRESENT')
        self.assertEqual(r['snapshot'], 'HTTPS_ADDRESS_PRESENT')
        self.assertFalse(r['usable_capture_verified'])
        self.assertNotIn('private', json.dumps(r))
        self.assertNotIn('example.invalid', json.dumps(r))

    def test_bad_device(self):
        self.assertEqual(self.check(did='124')['status'], 'TARGET_IDENTITY_MISMATCH')
        self.assertEqual(self.check(did='abc')['status'], 'EXPECTED_DEVICE_INVALID')

    def test_action_mismatch(self):
        v = self.fixture(); v['siid'] = 7
        self.assertEqual(self.check(v)['status'], 'ACTION_ID_MISMATCH')

    def test_error(self):
        v = self.fixture(); v['code'] = -1
        self.assertEqual(self.check(v)['status'], 'ACTION_REJECTED')

    def test_wrong_shape(self):
        v = self.fixture(); v['out'].append('extra')
        self.assertEqual(self.check(v)['status'], 'RESPONSE_SHAPE_REVIEW_REQUIRED')

    def test_expiration(self):
        for ttl in (True, -1, 3601, '3600'):
            v = self.fixture(); v['out'][2] = ttl
            self.assertEqual(self.check(v)['status'], 'EXPIRATION_INVALID')

    def test_positional_epoch_expiry(self):
        now = 1797088200
        for expiration in (now + 300, (now + 300) * 1000):
            with self.subTest(expiration=expiration):
                v = self.fixture()
                v['out'][2] = expiration
                result = classify_alexa_response(v, '123', now=now)
                self.assertEqual(result['expiration_seconds'], 300)
                self.assertNotIn(str(expiration), json.dumps(result))

    def test_tagged_values_in_any_order(self):
        now = 1797088200
        v = self.fixture()
        stream, still, _ = v['out']
        v['out'] = [{'piid': 8, 'value': (now + 300) * 1000},
                    {'piid': 6, 'value': stream}, {'piid': 7, 'value': still}]
        r = classify_alexa_response(v, '123', now=now)
        self.assertEqual(r['status'], 'RESPONSE_CLASSIFIED')
        self.assertEqual(r['expiration_seconds'], 300)
        self.assertEqual(r['snapshot'], 'HTTPS_ADDRESS_PRESENT')
        self.assertNotIn('example.invalid', json.dumps(r))
        v['out'][2]['piid'] = 6
        self.assertEqual(self.check(v)['status'], 'RESPONSE_SHAPE_REVIEW_REQUIRED')

    def test_epoch_outside_valid_window(self):
        now = 1797088200
        for seconds in (now - 1, now, now + 3601):
            v = self.fixture()
            v['out'][2] = seconds * 1000
            result = classify_alexa_response(v, '123', now=now)
            self.assertEqual(result['status'], 'EXPIRATION_INVALID')

    def test_invalid_scheme(self):
        v = self.fixture(); v['out'][0] = 'file:///fixture'; v['out'][1] = 'http://example.invalid/still'
        r = self.check(v)
        self.assertEqual((r['stream'], r['snapshot']), ('INVALID', 'INVALID'))

    def test_credentials_not_exposed(self):
        v = self.fixture(); v['out'][0] = 'rtsp://fixture-user:fixture-pass@example.invalid/test'
        r = self.check(v)
        self.assertEqual(r['stream'], 'AUTH_IN_URL_REVIEW_REQUIRED')
        self.assertNotIn('fixture-pass', json.dumps(r))

    def test_empty_snapshot(self):
        v = self.fixture(); v['out'][1] = ''
        self.assertEqual(self.check(v)['snapshot'], 'ABSENT')

    def test_bad_port(self):
        v = self.fixture(); v['out'][0] = 'rtsp://example.invalid:99999/test'
        self.assertEqual(self.check(v)['stream'], 'INVALID')


if __name__ == '__main__':
    unittest.main()
