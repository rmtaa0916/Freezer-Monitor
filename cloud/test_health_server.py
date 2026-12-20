import unittest
from unittest.mock import patch
from health_server import health

class HealthTest(unittest.TestCase):
    @patch("health_server.shutil.which", return_value="/usr/bin/mi")
    @patch("health_server.version", return_value="0.1.3")
    def test_ready(self, *args):
        with patch.dict("os.environ", {}, clear=True):
            data = health()
        self.assertEqual(data["status"], "STAGING_READY")
        self.assertFalse(data["camera_authorized"])
        self.assertFalse(data["monitoring_enabled"])
        self.assertFalse(data["fresh_frame_verified"])

    @patch("health_server.shutil.which", return_value=None)
    @patch("health_server.version", return_value="0.1.3")
    def test_missing_cli(self, *args):
        self.assertEqual(health()["status"], "DEPENDENCY_MISSING")

    @patch("health_server.shutil.which", return_value="/usr/bin/mi")
    @patch("health_server.version", return_value="0.1.3")
    @patch("health_server.HA_SHADOW_CACHE.latest", return_value={"captured_at": 1000,
        "reflection_shadow": {"status": "REFLECTION_CANDIDATE", "validated": True}})
    def test_recent_ha_frame_reports_advisory_monitoring_active(self, *args):
        with patch.dict("os.environ", {
            "FREEZER_CALIBRATION_ENABLED": "1",
            "FREEZER_HA_SHADOW_ENABLED": "1",
            "FREEZER_HA_SOURCE_ENABLED": "1",
        }):
            data = health()
        self.assertTrue(data["camera_authorized"])
        self.assertTrue(data["monitoring_enabled"])
        self.assertTrue(data["fresh_frame_verified"])
        self.assertFalse(data["alerts_enabled"])

    @patch("health_server.shutil.which", return_value="/usr/bin/mi")
    @patch("health_server.version", return_value="0.1.3")
    @patch("health_server.HA_SHADOW_CACHE.latest", return_value=None)
    def test_monitoring_status_stays_active_while_waiting_for_next_frame(self, *args):
        with patch.dict("os.environ", {
            "FREEZER_CALIBRATION_ENABLED": "1",
            "FREEZER_HA_SHADOW_ENABLED": "1",
            "FREEZER_HA_SOURCE_ENABLED": "1",
        }):
            data = health()
        self.assertTrue(data["camera_authorized"])
        self.assertTrue(data["monitoring_enabled"])
        self.assertFalse(data["fresh_frame_verified"])
        self.assertFalse(data["alerts_enabled"])

if __name__ == "__main__":
    unittest.main()
