import json
import subprocess
import unittest
from types import SimpleNamespace
from standalone_probe import probe, classify_output

class TestProbe(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(classify_output(json.dumps({"out":["https://livestreaming.io.mi.com/test.m3u8?synthetic=1"]})), "TRUSTED_HLS_ADDRESS_RECEIVED")
    def test_reject_hosts(self):
        for u in ["http://livestreaming.io.mi.com/a.m3u8", "https://livestreaming.io.mi.com.example.org/a.m3u8", "https://user@livestreaming.io.mi.com/a.m3u8"]:
            self.assertEqual(classify_output(json.dumps([u])), "NO_UNIQUE_HLS_ADDRESS")
    def test_multiple(self):
        self.assertEqual(classify_output(json.dumps(["https://livestreaming.io.mi.com/a.m3u8","https://livestreaming.io.mi.com/b.m3u8"])), "NO_UNIQUE_HLS_ADDRESS")
    def test_bad_json(self):
        self.assertEqual(classify_output("not json"), "UNRECOGNIZED_JSON")
    def test_auth(self):
        self.assertEqual(probe("123", lambda *a, **k: SimpleNamespace(returncode=10)), "AUTHORIZATION_REQUIRED")
    def test_invalid_device(self):
        self.assertEqual(probe("abc", lambda *a, **k: self.fail("unexpected call")), "INVALID_DEVICE_ID")
    def test_timeout(self):
        def timeout(*a, **k):
            raise subprocess.TimeoutExpired("mi", 35)
        self.assertEqual(probe("123", timeout), "TIMEOUT")

if __name__ == "__main__":
    unittest.main()
