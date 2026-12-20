"""Synthetic TLS fixtures for the in-process Render HLS origin adapter."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from persistent_hls import run
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except (ImportError, RuntimeError):
    FFMPEG = shutil.which("ffmpeg")

from secure_hls_origin import SecureHLSOrigin


class _FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        self.server.received.append((self.path, self.headers.get("Range")))
        status, headers, data = self.server.routes.get(self.path, (404, {}, b""))
        self.send_response_only(status)
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if data:
            self.wfile.write(data)


def _get(url, *, headers=None):
    try:
        with urlopen(Request(url, headers=headers or {}), timeout=6) as response:
            return response.status, response.read(), dict(response.headers)
    except HTTPError as exc:
        with exc:
            return exc.code, exc.read(), dict(exc.headers)


def _manifest(*lines):
    return ("#EXTM3U\n" + "\n".join(lines) + "\n").encode()


@unittest.skipUnless(shutil.which("openssl"), "requires OpenSSL test certificates")
class SecureOriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="synthetic-secure-hls-")
        cls.root = Path(cls.tmp.name)
        cls.servers = []
        cls.trusted, cls.trusted_server, cert = cls._server("trusted")
        cls.untrusted, cls.untrusted_server, _ = cls._server("untrusted")
        cls.context = ssl.create_default_context(cafile=cert)

    @classmethod
    def _server(cls, name):
        cert = cls.root / f"{name}.pem"
        key = cls.root / f"{name}.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        server = ThreadingHTTPServer(("127.0.0.1", 0), _FixtureHandler)
        server.routes = {}
        server.received = []
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.servers.append((server, thread))
        return f"https://127.0.0.1:{server.server_port}", server, str(cert)

    @classmethod
    def tearDownClass(cls):
        for server, thread in cls.servers:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        cls.tmp.cleanup()

    def setUp(self):
        for server, _ in self.servers:
            server.routes.clear()
            server.received.clear()

    def origin(self, path="/root.m3u8", **kwargs):
        return SecureHLSOrigin(self.trusted + path, allowed_hosts={"127.0.0.1"},
                               ssl_context=self.context, allow_local_test=True,
                               timeout=4, **kwargs)

    def test_rewrite_signed_relative_and_absolute_uri_attributes(self):
        root = "/directory/root.m3u8?sig=a%2Fb&x=1"
        self.trusted_server.routes[root] = (200, {}, _manifest(
            "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:1",
            '#EXT-X-KEY:METHOD=AES-128,URI="../key?sig=k%2B%2F"',
            f'#EXT-X-MAP:URI="{self.trusted}/init.mp4?sig=init%2Fone"',
            "#EXTINF:1.0,", "../media/s.ts?token=q%2Fr%2Bz", "#EXT-X-ENDLIST"))
        for path, body in (("/key?sig=k%2B%2F", b"test-key"),
                           ("/init.mp4?sig=init%2Fone", b"test-init"),
                           ("/media/s.ts?token=q%2Fr%2Bz", b"test-segment")):
            self.trusted_server.routes[path] = (200, {}, body)
        with self.origin(root) as origin:
            status, body, _ = _get(origin.url)
            self.assertEqual(status, 200)
            text = body.decode()
            self.assertNotIn("sig=", text)
            self.assertNotIn("token=q", text)
            self.assertNotIn(self.trusted, text)
            self.assertNotIn("/directory/", text)
            urls = re.findall(r'http://127\.0\.0\.1:[0-9]+/[^"\s,]+', text)
            self.assertEqual(len(urls), 3)
            self.assertEqual([url.rsplit(".", 1)[-1] for url in urls], ["key", "mp4", "ts"])
            self.assertEqual([_get(url)[1] for url in urls], [b"test-key", b"test-init", b"test-segment"])
            summary = origin.summary()
            self.assertEqual(summary["initial_manifest_http_status"], 200)
            self.assertEqual(summary["upstream_requests"], 4)
            self.assertEqual(summary["manifest_requests"], 1)
            self.assertEqual(summary["key_requests"], 1)
            self.assertEqual(summary["segment_requests"], 2)
            self.assertNotIn("sig=", repr(summary))
            self.assertNotIn("test-segment", repr(summary))
            bad_path = origin.url.replace(origin._session, "wrong-session")
            self.assertEqual(_get(bad_path)[0], 404)
        self.assertEqual([request[0] for request in self.trusted_server.received],
                         [root, "/key?sig=k%2B%2F", "/init.mp4?sig=init%2Fone", "/media/s.ts?token=q%2Fr%2Bz"])
        self.assertIsNone(origin.url)

    def test_nested_manifest_rewritten_recursively(self):
        self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
            '#EXT-X-STREAM-INF:BANDWIDTH=10000,CODECS="avc1.42e01e,mp4a.40.2"',
            "nested/track?token=playlist"))
        self.trusted_server.routes["/nested/track?token=playlist"] = (200, {}, _manifest(
            "#EXTINF:1,", "media.ts?token=segment", "#EXT-X-ENDLIST"))
        self.trusted_server.routes["/nested/media.ts?token=segment"] = (200, {}, b"synthetic")
        with self.origin() as origin:
            status, body, _ = _get(origin.url)
            self.assertEqual(status, 200)
            nested = body.decode().splitlines()[-1]
            self.assertTrue(nested.endswith(".m3u8"))
            status, body, _ = _get(nested)
            self.assertEqual(status, 200)
            segment = body.decode().splitlines()[-2]
            self.assertEqual(_get(segment)[1], b"synthetic")
            self.assertEqual(origin.summary()["manifest_requests"], 2)

    def test_media_sequence_roll_not_just_playlist_rewrites(self):
        with self.origin() as origin:
            for sequence in (10, 10, 11, 14):
                self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
                    f"#EXT-X-MEDIA-SEQUENCE:{sequence}", "#EXTINF:1,", "media.ts"))
                self.assertEqual(_get(origin.url)[0], 200)
            summary = origin.summary()
            self.assertEqual(summary["manifest_rewrites"], 4)
            self.assertEqual(summary["media_sequence_observations"], 4)
            self.assertEqual(summary["media_sequence_advances"], 2)
            self.assertEqual(summary["media_sequence_delta"], 4)
            self.assertFalse(summary["endlist_seen"])
            self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
                "#EXT-X-MEDIA-SEQUENCE:14", "#EXTINF:1,", "media.ts", "#EXT-X-ENDLIST"))
            self.assertEqual(_get(origin.url)[0], 200)
            self.assertTrue(origin.summary()["endlist_seen"])

    def test_trusted_manifest_untrusted_nested_segment_fails_closed(self):
        self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
            "#EXTINF:1,", self.untrusted + "/media.ts?sig=secret", "#EXT-X-ENDLIST"))
        self.untrusted_server.routes["/media.ts?sig=secret"] = (200, {}, b"never-admitted")
        with self.origin() as origin:
            status, body, _ = _get(origin.url)
            self.assertEqual(status, 200)
            segment = body.decode().splitlines()[-2]
            status, data, _ = _get(segment)
            self.assertEqual(status, 502)
            self.assertEqual(data, b"")
            summary = origin.summary()
            self.assertEqual(summary["tls_verification_failures"], 1)
            self.assertEqual(summary["segment_failures"], 1)
            self.assertNotIn("secret", repr(summary))
            self.assertNotIn("never-admitted", repr(summary))
        self.assertEqual(self.untrusted_server.received, [])

    def test_untrusted_initial_manifest_fails_closed(self):
        with SecureHLSOrigin(self.untrusted + "/root.m3u8", allowed_hosts=["127.0.0.1"],
                             ssl_context=self.context, allow_local_test=True, timeout=4) as origin:
            self.assertEqual(_get(origin.url)[0], 502)
            self.assertEqual(origin.summary()["tls_verification_failures"], 1)
            self.assertIsNone(origin.summary()["initial_manifest_http_status"])

    def test_redirect_rejected_not_followed(self):
        self.trusted_server.routes["/root.m3u8"] = (302, {"Location": self.trusted + "/other?secret=1"}, b"")
        self.trusted_server.routes["/other?secret=1"] = (200, {}, b"not-fetched")
        with self.origin() as origin:
            status, data, headers = _get(origin.url)
            self.assertEqual(status, 502)
            self.assertEqual(data, b"")
            self.assertNotIn("Location", headers)
            self.assertEqual(origin.summary()["redirect_rejections"], 1)
            self.assertEqual(origin.summary()["initial_manifest_http_status"], 302)
        self.assertEqual(self.trusted_server.received, [("/root.m3u8", None)])

    def test_host_policy_rejects_unapproved_manifest_reference(self):
        self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
            "#EXTINF:1,", "https://unapproved.invalid/segment.ts?secret=1", "#EXT-X-ENDLIST"))
        with self.origin() as origin:
            self.assertEqual(_get(origin.url)[0], 502)
            self.assertEqual(origin.summary()["HLS_HOST_REJECTED"], 1)
            self.assertEqual(origin.summary()["upstream_requests"], 1)

    def test_unsupported_fetchable_tag_and_uri_fail_closed(self):
        for line in ('#EXT-X-CONTENT-STEERING:SERVER-URI="https://unapproved.invalid/a"',
                     '#EXT-X-KEY:METHOD=AES-128,URI=unquoted',
                     '#EXT-X-DEFINE:NAME="a",VALUE="a"'):
            self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(line))
            with self.origin() as origin:
                self.assertEqual(_get(origin.url)[0], 502)
                self.assertEqual(origin.summary()["manifest_failures"], 1)

    def test_range_and_oversized_segment(self):
        self.trusted_server.routes["/root.m3u8"] = (200, {}, _manifest(
            "#EXTINF:1,", "media.ts", "#EXT-X-ENDLIST"))
        self.trusted_server.routes["/media.ts"] = (206, {"Content-Range": "bytes 0-3/8"}, b"abcd")
        with self.origin(max_manifest_bytes=256, max_segment_bytes=256) as origin:
            segment = _get(origin.url)[1].decode().splitlines()[-2]
            status, data, headers = _get(segment, headers={"Range": "bytes=0-3"})
            self.assertEqual((status, data), (206, b"abcd"))
            self.assertEqual(headers["Content-Range"], "bytes 0-3/8")
            self.assertEqual(self.trusted_server.received[-1], ("/media.ts", "bytes=0-3"))
            self.trusted_server.routes["/media.ts"] = (200, {}, b"x" * 300)
            self.assertEqual(_get(segment)[0], 502)
            self.assertEqual(origin.summary()["HLS_HOST_REJECTED"], 0)
            self.assertEqual(origin.summary()["rejection_reasons"]["HLS_BODY_SIZE_LIMIT"], 1)

    def test_default_host_and_tls_policy_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "HLS_HOST_REJECTED"):
            SecureHLSOrigin(self.trusted + "/root.m3u8", allow_local_test=True)
        with self.assertRaisesRegex(ValueError, "INSECURE_TLS_CONTEXT"):
            SecureHLSOrigin(self.trusted + "/root.m3u8", allowed_hosts={"127.0.0.1"},
                            ssl_context=ssl._create_unverified_context(), allow_local_test=True)
        with self.assertRaisesRegex(ValueError, "HLS_HOST_REJECTED"):
            SecureHLSOrigin(self.trusted + "/root.m3u8", allowed_hosts={"127.0.0.1"})

    @unittest.skipUnless(FFMPEG, "requires FFmpeg synthetic source")
    def test_ffmpeg_decodes_via_opaque_loopback_but_not_untrusted_media(self):
        fixture = self.root / "video"
        fixture.mkdir(exist_ok=True)
        subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=4", "-t", "2",
                        "-c:v", "libx264", "-preset", "ultrafast", "-threads", "1",
                        "-g", "4", "-sc_threshold", "0", "-f", "hls", "-hls_time", "1",
                        "-hls_list_size", "0", "-hls_segment_filename", str(fixture / "p%03d.ts"),
                        str(fixture / "root.m3u8")], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        manifest = (fixture / "root.m3u8").read_bytes()
        self.trusted_server.routes["/root.m3u8"] = (200, {}, manifest)
        for segment in fixture.glob("*.ts"):
            self.trusted_server.routes["/" + segment.name] = (200, {}, segment.read_bytes())
            self.untrusted_server.routes["/" + segment.name] = (200, {}, segment.read_bytes())
        with self.origin() as origin:
            result = run(origin.url, ffmpeg=FFMPEG, duration=1, startup_timeout=8, stale_after=2, allow_local_test=True)
            self.assertTrue(result["first_frame_success"], result)
            self.assertTrue(result["decoder_closed"], result)
            self.assertGreaterEqual(origin.summary()["segment_requests"], 1)
        nested = "\n".join(self.untrusted + "/" + line if line.endswith(".ts") else line
                           for line in manifest.decode().splitlines()) + "\n"
        self.trusted_server.routes["/root.m3u8"] = (200, {}, nested.encode())
        with self.origin() as origin:
            result = run(origin.url, ffmpeg=FFMPEG, duration=1, startup_timeout=8, stale_after=2, allow_local_test=True)
            self.assertFalse(result["first_frame_success"], result)
            self.assertGreaterEqual(origin.summary()["tls_verification_failures"], 1)


if __name__ == "__main__":
    unittest.main()
