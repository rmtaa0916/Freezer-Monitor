import unittest
from datetime import datetime, timezone
from unittest.mock import Mock
from stream_lease_gate import window_id, select_calibration


class LeaseGateTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,13,3,0,tzinfo=timezone.utc)
        self.config = {'FREEZER_LEASE_CALIBRATION_ENABLED':'1',
            'FREEZER_LEASE_CALIBRATION_START_UTC':'2026-12-13T03:00:00Z',
            'FREEZER_LEASE_CALIBRATION_END_UTC':'2026-12-13T03:15:00Z'}
        self.baseline = Mock(return_value='baseline')
        self.reuse = Mock(return_value='reuse')
        self.addCleanup(self.run_gate, {})

    def run_gate(self, config):
        return select_calibration({}, b'fixture', config, now=self.now,
                                  baseline=self.baseline, reusable=self.reuse)

    def test_disabled_default(self):
        self.assertEqual(self.run_gate({}), 'baseline')
        self.reuse.assert_not_called()

    def test_active_window(self):
        self.assertEqual(self.run_gate(self.config), 'reuse')
        self.baseline.assert_not_called()

    def test_expired_window(self):
        self.now = self.now.replace(minute=15)
        self.assertEqual(self.run_gate(self.config), 'baseline')

    def test_future_window(self):
        self.config['FREEZER_LEASE_CALIBRATION_START_UTC']='2026-12-13T03:01:00Z'
        self.assertEqual(self.run_gate(self.config), 'baseline')

    def test_too_long(self):
        self.config['FREEZER_LEASE_CALIBRATION_END_UTC']='2026-12-13T03:15:01Z'
        self.assertEqual(self.run_gate(self.config), 'baseline')

    def test_malformed_window(self):
        self.config['FREEZER_LEASE_CALIBRATION_END_UTC']='invalid'
        self.assertIsNone(window_id(self.config, self.now))

    def test_window_reuses_same_lease(self):
        self.run_gate(self.config); first = self.reuse.call_args.args[2]
        self.run_gate(self.config); second = self.reuse.call_args.args[2]
        self.assertIs(first, second)

    def test_disabled_resets_lease(self):
        self.run_gate(self.config); first = self.reuse.call_args.args[2]
        self.run_gate({}); self.run_gate(self.config)
        self.assertIsNot(first, self.reuse.call_args.args[2])
