import unittest
from unittest.mock import patch
from health_server import health

class HealthTest(unittest.TestCase):
    @patch("health_server.shutil.which", return_value="/usr/bin/mi")
    @patch("health_server.version", return_value="0.1.3")
    def test_ready(self, *args):
        data = health()
        self.assertEqual(data["status"], "STAGING_READY")
        self.assertFalse(data["camera_authorized"])
        self.assertFalse(data["monitoring_enabled"])
        self.assertFalse(data["fresh_frame_verified"])

    @patch("health_server.shutil.which", return_value=None)
    @patch("health_server.version", return_value="0.1.3")
    def test_missing_cli(self, *args):
        self.assertEqual(health()["status"], "DEPENDENCY_MISSING")

if __name__ == "__main__":
    unittest.main()
