import base64
import hashlib
import unittest

from ha_shadow import HomeAssistantFrameCache, parse_shadow_frame, store_with_reflection


class HomeAssistantShadowTests(unittest.TestCase):
    def setUp(self):
        self.jpeg = b"\xff\xd8synthetic-frame\xff\xd9"
        self.data = {"captured_at": 1000,
            "fingerprint": hashlib.sha256(self.jpeg).hexdigest()[:16],
            "image_b64": base64.b64encode(self.jpeg).decode("ascii")}

    def test_frame_validation_and_cache_round_trip(self):
        cache = HomeAssistantFrameCache()
        result = cache.store(self.data, now=1000)
        self.assertEqual(result["status"], "HA_SHADOW_FRAME_STORED")
        self.assertFalse(result["monitoring_enabled"])
        frame = cache.latest(now=1000)
        self.assertEqual(frame["jpeg"], self.jpeg)
        self.assertEqual(frame["fingerprint"], self.data["fingerprint"])

    def test_store_response_includes_unvalidated_reflection_candidate(self):
        cache = HomeAssistantFrameCache()
        result = store_with_reflection(cache, self.data, observer=lambda jpeg: {
            "status": "REFLECTION_CANDIDATE", "candidate": -85, "validated": True}, now=1000)
        self.assertEqual(result["reflection_shadow"], {
            "status": "REFLECTION_CANDIDATE", "candidate": -85, "validated": True})
        self.assertTrue(result["monitoring_enabled"])
        self.assertTrue(result["advisory_monitoring_enabled"])
        self.assertTrue(result["fresh_frame_verified"])
        self.assertTrue(result["shadow_only"])

    def test_stale_frame_is_rejected_and_not_cached(self):
        cache = HomeAssistantFrameCache()
        self.data["captured_at"] = 879
        with self.assertRaisesRegex(ValueError, "HA_SHADOW_FRAME_STALE"):
            cache.store(self.data, now=1000)
        self.assertIsNone(cache.latest(now=1000))

    def test_nonadvancing_capture_time_is_rejected(self):
        cache = HomeAssistantFrameCache()
        cache.store(self.data, now=1000)
        with self.assertRaisesRegex(ValueError, "HA_SHADOW_FRAME_NOT_ADVANCING"):
            cache.store(self.data, now=1000)

    def test_cache_expires_after_two_minutes(self):
        cache = HomeAssistantFrameCache()
        cache.store(self.data, now=1000)
        self.assertIsNone(cache.latest(now=1121))

    def test_fingerprint_mismatch_is_rejected(self):
        self.data["fingerprint"] = "0" * 16
        with self.assertRaisesRegex(ValueError, "HA_SHADOW_FINGERPRINT_MISMATCH"):
            parse_shadow_frame(self.data, now=1000)


if __name__ == "__main__":
    unittest.main()
