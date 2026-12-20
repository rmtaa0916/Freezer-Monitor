import base64
import hashlib
import json
import os
import pathlib
import tempfile
import unittest

from ha_shadow_worker import fetch_jpeg, load_config, save_config, submit


class Response:
    def __init__(self, body, mime="image/jpeg", status=200):
        self.body, self.status = body, status
        self.headers = type("Headers", (), {"get_content_type": lambda self: mime})()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, size=-1):
        return self.body if size < 0 else self.body[:size]


class Opener:
    def __init__(self, jpeg):
        self.jpeg = jpeg
        self.request = None

    def open(self, request, timeout):
        if request.get_method() == "GET":
            return Response(self.jpeg)
        self.request = request
        request_id = request.get_header("X-freezer-request-id")
        body = json.loads(request.data)
        return Response(json.dumps({"status": "HA_SHADOW_FRAME_STORED", "request_id": request_id,
            "shadow_only": True, "monitoring_enabled": False}).encode(), "application/json")


class HomeAssistantShadowWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.temp.name) / "private" / "config.json"
        self.config = {"ha_token": "ha-local-token", "ha_shadow_token": "a" * 64}
        self.jpeg = b"\xff\xd8synthetic-frame\xff\xd9"

    def tearDown(self):
        self.temp.cleanup()

    def test_config_is_saved_private_and_read_back(self):
        save_config(self.config, self.path)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(load_config(self.path), self.config)

    def test_fetch_jpeg_checks_type_and_integrity(self):
        captured, jpeg = fetch_jpeg("token", Opener(self.jpeg), now=1234)
        self.assertEqual(captured, 1234)
        self.assertEqual(jpeg, self.jpeg)

    def test_submit_posts_frame_to_shadow_route_and_checks_stored_response(self):
        opener = Opener(self.jpeg)
        output = []
        import contextlib
        import io
        from unittest.mock import patch
        with patch("ha_shadow_worker.append_record"):
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                submit(self.config, opener=opener, now=1234)
        output.append(stdout.getvalue())
        self.assertIn("HA_SHADOW_FRAME_STORED", output[0])
        self.assertTrue(opener.request.full_url.endswith("/v1/camera/ha-shadow-frame"))
        self.assertEqual(opener.request.get_header("Authorization"), "Bearer " + self.config["ha_shadow_token"])
        data = json.loads(opener.request.data)
        self.assertEqual(data["fingerprint"], hashlib.sha256(self.jpeg).hexdigest()[:16])
        self.assertEqual(base64.b64decode(data["image_b64"]), self.jpeg)
        self.assertNotIn("ha_token", opener.request.data.decode())

    def test_append_record_creates_restricted_jsonl(self):
        from ha_shadow_worker import append_record
        path = self.path.parent / "trial.jsonl"
        append_record({"status": "OK", "validated": False}, path)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(path.read_text()), {"status": "OK", "validated": False})


if __name__ == "__main__":
    unittest.main()
