import unittest
from stream_lease import StreamLease


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.calls = 0
        self.decodes = 0
        self.ttl = None
        self.lease = StreamLease(clock=lambda: self.now)
        self.scope = ('camera', 1, 'hls', 2)
        self.address_ok = True
        self.image_ok = True
        self.fail = False
        self.slow = False

    def acquire(self):
        self.calls += 1
        if self.slow:
            self.now += 280
        return ('fixture-address-' + str(self.calls), self.ttl)

    def decode(self, address):
        self.decodes += 1
        if self.fail:
            raise RuntimeError('UPSTREAM_CONNECTION_FAILED')
        return b'fixture-image'

    def sample(self, scope=None):
        return self.lease.sample(self.scope if scope is None else scope,
            acquire=self.acquire, accept_address=lambda a: self.address_ok,
            decode=self.decode, accept_image=lambda b: self.image_ok)

    def test_reuse(self):
        self.sample(); self.now = 200; self.sample()
        self.assertEqual((self.calls, self.decodes), (1, 2))

    def test_default_expiration(self):
        self.sample(); self.now = 270; self.sample()
        self.assertEqual(self.calls, 2)

    def test_provider_expiration_margin(self):
        self.ttl = 60; self.sample(); self.now = 50; self.sample()
        self.assertEqual(self.calls, 2)

    def test_scope_change(self):
        self.sample(); self.sample(('camera', 2, 'hls', 2))
        self.assertEqual(self.calls, 2)

    def test_failed_decode_invalidates_no_retry(self):
        self.sample(); self.fail = True
        with self.assertRaises(RuntimeError): self.sample()
        self.assertEqual(self.calls, 1)
        self.fail = False; self.sample()
        self.assertEqual(self.calls, 2)

    def test_rejected_image_not_cached(self):
        self.image_ok = False
        with self.assertRaises(ValueError): self.sample()
        self.image_ok = True; self.sample()
        self.assertEqual(self.calls, 2)

    def test_address_rechecked(self):
        self.sample(); self.address_ok = False
        with self.assertRaises(ValueError): self.sample()
        self.assertEqual(self.decodes, 1)
        self.address_ok = True; self.sample()
        self.assertEqual(self.calls, 2)

    def test_invalid_expiration(self):
        self.ttl = 5
        with self.assertRaises(ValueError): self.sample()
        self.assertEqual(self.decodes, 0)

    def test_expired_during_acquire(self):
        self.slow = True
        with self.assertRaises(ValueError): self.sample()
        self.assertEqual(self.decodes, 0)

    def test_explicit_invalidation(self):
        self.sample(); self.lease.invalidate(); self.sample()
        self.assertEqual(self.calls, 2)

    def test_known_long_expiration_reuses_at_five_minutes(self):
        self.ttl = 3600; self.sample(); self.now = 300; self.sample()
        self.assertEqual((self.calls, self.decodes), (1, 2))
        self.now = 600; self.sample()
        self.assertEqual(self.calls, 2)

    def test_out_of_range_provider_expiration(self):
        self.ttl = 3601
        with self.assertRaises(ValueError): self.sample()
        self.assertEqual(self.decodes, 0)
