import base64
import hashlib
import json
import os
import pathlib
import tempfile
import unittest

from ha_shadow_worker import (capture_hls_jpeg, fetch_hls_transport_stream, fetch_jpeg, fresh_hls_url,
    load_config, save_config, save_latest_snapshot, submit)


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
    def __init__(self):
        self.request = None

    def open(self, request, timeout):
        self.request = request
        request_id = request.get_header("X-freezer-request-id")
        body = json.loads(request.data)
        return Response(json.dumps({"status": "HA_SHADOW_FRAME_STORED", "request_id": request_id,
            "shadow_only": True, "monitoring_enabled": True,
            "advisory_monitoring_enabled": True, "fresh_frame_verified": True,
            "reflection_shadow": {"status": "REFLECTION_CANDIDATE", "candidate": -85,
                                  "validated": True}}).encode(), "application/json")


class HlsOpener:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.urls = []

    def open(self, request, timeout):
        self.urls.append(request.full_url)
        body = next(self.responses)
        if isinstance(body,BaseException):
            raise body
        return Response(body, "application/vnd.apple.mpegurl" if body.startswith(b"#EXTM3U") else "video/mp2t")


class HomeAssistantShadowWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.temp.name) / "private" / "config.json"
        self.config = {"ha_shadow_token": "a" * 64}
        self.jpeg = b"\xff\xd8synthetic-frame\xff\xd9"

    def tearDown(self):
        self.temp.cleanup()

    def test_hls_404_preserves_request_kind_without_url(self):
        from urllib.error import HTTPError
        url="https://sg16.livestreaming.io.mi.com/hlstranscoder/live.m3u8"
        cases=[
            ("initial_playlist",[]),
            ("variant_playlist",[b"#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1\nvariant.m3u8\n"]),
            ("media_segment",[b"#EXTM3U\n#EXTINF:1,\nsegment.ts\n"]),
        ]
        for kind, prefix in cases:
            with self.subTest(kind=kind):
                opener=HlsOpener(prefix+[HTTPError(url,404,"Not Found",{},None)])
                with self.assertRaisesRegex(ValueError,"^HA_HLS_UPSTREAM_404$") as caught:
                    fetch_hls_transport_stream(url,opener=opener)
                self.assertEqual(caught.exception.hls_kind,kind)

    def test_config_is_saved_private_and_read_back(self):
        save_config(self.config, self.path)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(load_config(self.path), self.config)

    def test_config_rejects_unused_home_assistant_token(self):
        save_config({**self.config, "ha_token": "unused"}, self.path)
        with self.assertRaisesRegex(ValueError, "CONFIG_INVALID"):
            load_config(self.path)

    def test_fresh_hls_url_is_read_from_private_config_without_displaying_it(self):
        path = self.path.parent / "hls.yaml"
        url = "https://sg16.livestreaming.io.mi.com/hlstranscoder/live.m3u8?signature=secret"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_text("streams:\n  mi360: " + json.dumps(url) + "\n")
        path.chmod(0o600)
        from unittest.mock import patch
        with patch("ha_shadow_worker.subprocess.run") as run:
            run.return_value.returncode = 0
            self.assertEqual(fresh_hls_url(path, project=path.parent, python="py", helper="helper"), url)
        self.assertEqual(run.call_args.kwargs["stdout"], -3)

    def test_capture_hls_jpeg_checks_integrity(self):
        from unittest.mock import patch
        def fake_run(args, **kwargs):
            self.assertEqual(args[-1], "pipe:1")
            self.assertIn(b"\x47", kwargs["input"])
            return type("Result", (), {"returncode": 0, "stderr": b"", "stdout": self.jpeg})()
        with patch("ha_shadow_worker.fetch_hls_transport_stream", return_value=b"\x47" + b"x" * 187), patch("ha_shadow_worker.subprocess.run", side_effect=fake_run):
            captured, jpeg = capture_hls_jpeg("https://sg16.livestreaming.io.mi.com/hlstranscoder/x", ffmpeg="ffmpeg", now=1234)
        self.assertEqual(captured, 1234)
        self.assertEqual(jpeg, self.jpeg)

    def test_local_decoder_stderr_404_is_not_upstream(self):
        from unittest.mock import patch
        url = "https://sg16.livestreaming.io.mi.com/hlstranscoder/x"
        with patch("ha_shadow_worker.fetch_hls_transport_stream", return_value=b"\x47" + b"x" * 187), patch(
                "ha_shadow_worker.subprocess.run") as run:
            run.return_value.returncode = 1
            run.return_value.stderr = b"pipe:0: Invalid data at byte 404"
            run.return_value.stdout = b""
            with self.assertRaisesRegex(ValueError, "^HA_HLS_CAPTURE_FAILED$") as caught:
                capture_hls_jpeg(url, ffmpeg="ffmpeg")
            self.assertFalse(hasattr(caught.exception, "hls_kind"))
            self.assertIn("pipe:0", run.call_args.args[0])

    def test_initial_playlist_404_never_runs_local_decoder(self):
        from urllib.error import HTTPError
        from unittest.mock import patch
        from ha_shadow_worker import fetch_hls_transport_stream as real_fetch
        url = "https://sg16.livestreaming.io.mi.com/hlstranscoder/x"
        opener = HlsOpener([HTTPError(url, 404, "Not Found", {}, None)])
        with patch("ha_shadow_worker.fetch_hls_transport_stream", side_effect=lambda u: real_fetch(u, opener=opener)), patch(
                "ha_shadow_worker.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "^HA_HLS_UPSTREAM_404$") as caught:
                capture_hls_jpeg(url, ffmpeg="ffmpeg")
            self.assertEqual(caught.exception.hls_kind, "initial_playlist")
            run.assert_not_called()

    def test_hls_fetch_follows_nested_playlist_and_reads_ts(self):
        segment = bytes([0x47]) + b"x" * 187
        opener = HlsOpener([
            b"#EXTM3U\nlevel2.m3u8?token=a\n",
            b"#EXTM3U\n#EXTINF:2,\nsegment.ts?token=b\n",
            segment,
        ])
        url = "https://sg16.livestreaming.io.mi.com/hlstranscoder/root.m3u8?signature=x"
        self.assertEqual(fetch_hls_transport_stream(url, opener=opener), segment)
        self.assertTrue(opener.urls[-1].endswith("segment.ts?token=b"))

    def test_hls_fetch_rejects_playlist_redirect_to_untrusted_host(self):
        opener = HlsOpener([b"#EXTM3U\nhttps://attacker.example/segment.ts\n"])
        url = "https://sg16.livestreaming.io.mi.com/hlstranscoder/root.m3u8?signature=x"
        with self.assertRaisesRegex(ValueError, "HA_HLS_URL_REJECTED"):
            fetch_hls_transport_stream(url, opener=opener)

    def test_fetch_retries_once_with_a_new_hls_session_after_404(self):
        urls = []
        refreshes = []
        def refresh():
            refreshes.append(True)
            return "session-" + str(len(refreshes))
        def capture(url, now=None):
            urls.append(url)
            if len(urls) == 1:
                raise ValueError("HA_HLS_UPSTREAM_404")
            return 1234, self.jpeg
        self.assertEqual(fetch_jpeg(now=1234, url_refresh=refresh, capture=capture,
                                    pause=lambda _: None), (1234, self.jpeg))
        self.assertEqual(urls, ["session-1", "session-1"])
        self.assertEqual(len(refreshes), 1)

    def test_fetch_refreshes_session_after_persistent_404(self):
        urls = []
        def refresh():
            return "session-" + str(len(urls) // 2 + 1)
        def capture(url, now=None):
            urls.append(url)
            if url == "session-1":
                raise ValueError("HA_HLS_UPSTREAM_404")
            return 1234, self.jpeg
        self.assertEqual(fetch_jpeg(now=1234, url_refresh=refresh, capture=capture,
                                    pause=lambda _: None), (1234, self.jpeg))
        self.assertEqual(urls, ["session-1", "session-1", "session-2"])

    def test_submit_posts_frame_to_shadow_route_and_checks_stored_response(self):
        opener = Opener()
        output = []
        import contextlib
        import io
        from unittest.mock import patch
        with patch("ha_shadow_worker.append_record") as append, patch("ha_shadow_worker.save_latest_snapshot") as save, patch("ha_shadow_worker.fetch_jpeg", return_value=(1234, self.jpeg)), patch("ha_shadow_worker.last_success_fingerprint", return_value=None):
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                submit(self.config, opener=opener, now=1234)
        save.assert_called_once_with(self.jpeg)
        output.append(stdout.getvalue())
        self.assertIn("HA_SHADOW_FRAME_STORED", output[0])
        self.assertTrue(opener.request.full_url.endswith("/v1/camera/ha-shadow-frame"))
        self.assertEqual(opener.request.get_header("Authorization"), "Bearer " + self.config["ha_shadow_token"])
        data = json.loads(opener.request.data)
        self.assertEqual(data["fingerprint"], hashlib.sha256(self.jpeg).hexdigest()[:16])
        self.assertEqual(base64.b64decode(data["image_b64"]), self.jpeg)
        self.assertNotIn("ha_token", opener.request.data.decode())
        stored = append.call_args_list[-1].args[0]
        self.assertEqual(stored["server_reflection_candidate"], -85)
        self.assertTrue(stored["validated"])

    def test_latest_snapshot_replaces_only_the_requested_file_atomically(self):
        path = self.path.parent / "latest.jpg"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(b"old")
        self.assertEqual(save_latest_snapshot(self.jpeg, path), path)
        self.assertEqual(path.read_bytes(), self.jpeg)
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["latest.jpg"])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_submit_rejects_unchanged_camera_image(self):
        from unittest.mock import patch
        with patch("ha_shadow_worker.fetch_jpeg", return_value=(1234, self.jpeg)), patch(
                "ha_shadow_worker.last_success_fingerprint", return_value=hashlib.sha256(self.jpeg).hexdigest()[:16]):
            with self.assertRaisesRegex(ValueError, "HA_FRAME_UNCHANGED"):
                submit(self.config, opener=Opener(), now=1234)

    def test_append_record_creates_restricted_jsonl(self):
        from ha_shadow_worker import append_record
        path = self.path.parent / "trial.jsonl"
        append_record({"status": "OK", "validated": False}, path)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(path.read_text()), {"status": "OK", "validated": False})


if __name__ == "__main__":
    unittest.main()
