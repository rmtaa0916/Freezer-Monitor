"""Unit and localhost HLS integration tests; no Xiaomi/Render calls."""

from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import tempfile
import threading
import time
import unittest

from persistent_hls import PersistentHLSDecoder, run
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except (ImportError, RuntimeError):
    FFMPEG = shutil.which("ffmpeg")



class DecoderUnitTests(unittest.TestCase):
    def test_static_jpeg_can_advance_with_pts(self):
        decoder = PersistentHLSDecoder(stale_after=5)
        now = time.monotonic()
        decoder._record(b"static-scene", 0, 0.0, now - 1)
        decoder._record(b"static-scene", 1, 1.0, now)
        self.assertEqual(decoder.latest().sequence, 1)
        self.assertEqual(decoder.latest().jpeg, b"static-scene")
        decoder._record(b"different-scene", 2, 1.0, now + 1)
        self.assertEqual(decoder.latest().sequence, 1)
        self.assertEqual(decoder.latest().received_at, now)

    def test_duplicate_pts_does_not_refresh_age(self):
        decoder = PersistentHLSDecoder(stale_after=0.1)
        now = time.monotonic()
        decoder._record(b"initial", 0, 0.0, now - 1.0)
        decoder._record(b"duplicated", 1, 0.0, now)
        self.assertIsNone(decoder.latest())
        self.assertEqual(decoder._error, "MEDIA_STALE")

    def test_large_pts_gap_fails_closed(self):
        decoder = PersistentHLSDecoder(stale_after=1.0)
        now = time.monotonic()
        decoder._record(b"a", 0, 0.0, now - 2)
        decoder._record(b"b", 1, 2.0, now)
        self.assertIsNone(decoder.latest())
        self.assertEqual(decoder._error, "MEDIA_STALE")

    def test_sequence_mismatch_fails_closed(self):
        decoder = PersistentHLSDecoder()
        decoder._record(b"a", 0, 0.0, time.monotonic())
        decoder._record(b"b", 3, 1.0, time.monotonic())
        self.assertIsNone(decoder.latest())
        self.assertEqual(decoder._error, "MEDIA_PTS_SEQUENCE_MISMATCH")

    def test_nonlocal_http_and_file_scheme_rejected_without_secret(self):
        decoder = PersistentHLSDecoder(allow_local_test=True)
        for url in ("http://example.com/a.m3u8?private=secret", "file:///tmp/secret"):
            with self.assertRaises(ValueError) as raised:
                decoder.start(url)
            self.assertNotIn("secret", str(raised.exception))

    def test_closed_instance_rejects_reopen(self):
        decoder = PersistentHLSDecoder()
        decoder.close()
        with self.assertRaisesRegex(RuntimeError, "single use"):
            decoder.start("https://example.com/index.m3u8")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@unittest.skipUnless(FFMPEG, "requires FFmpeg")
class LocalHLSIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="synthetic-hls-")
        self.root = Path(self.tmp.name)
        self.http = ThreadingHTTPServer(("127.0.0.1", 0),
                                     partial(QuietHandler, directory=self.root))
        self.http_thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.http_thread.start()
        self.origin = f"http://127.0.0.1:{self.http.server_port}"
        self.producers = []
        self.tls_servers = []

    def tearDown(self):
        for producer in self.producers:
            if producer.poll() is None:
                producer.terminate()
                try:
                    producer.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    producer.kill()
                    producer.wait(timeout=3)
        self.http.shutdown()
        self.http.server_close()
        self.http_thread.join(timeout=3)
        for server, thread in self.tls_servers:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
        self.tmp.cleanup()

    def producer(self, *, live: bool, duration: int = 6):
        args = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
        if live:
            args += ["-re"]
        args += ["-f", "lavfi", "-i", "testsrc2=size=160x90:rate=4"]
        if not live:
            args += ["-t", str(duration)]
        args += ["-c:v", "libx264", "-preset", "ultrafast", "-threads", "1",
                 "-g", "4", "-sc_threshold", "0", "-f", "hls", "-hls_time", "1",
                 "-hls_list_size", "5" if live else "0"]
        if live:
            args += ["-hls_flags", "delete_segments+omit_endlist+program_date_time"]
        args += ["-hls_segment_filename", str(self.root / "seg%05d.ts"),
                 str(self.root / "index.m3u8")]
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.producers.append(proc)
        return proc

    def wait_playlist(self, producer, *, segments=2, timeout=12):
        deadline = time.monotonic() + timeout
        playlist = self.root / "index.m3u8"
        while time.monotonic() < deadline:
            if playlist.exists() and playlist.read_text().count("#EXTINF:") >= segments:
                return
            if producer.poll() not in (None, 0):
                break
            time.sleep(0.1)
        self.fail("synthetic playlist did not become ready")

    def test_live_hls_advances_and_reuses_one_decoder(self):
        producer = self.producer(live=True)
        self.wait_playlist(producer)
        duration = float(os.getenv("COLDWATCH_SYNTHETIC_DURATION", "8"))
        pids = set()
        sequences = []

        def probe(owner):
            pids.add(owner._proc.pid)
            frame = owner.latest()
            if frame:
                self.assertTrue(frame.jpeg.startswith(b"\xff\xd8"))
                self.assertTrue(frame.jpeg.endswith(b"\xff\xd9"))
                sequences.append(frame.sequence)

        result = run(self.origin + "/index.m3u8", ffmpeg=FFMPEG, duration=duration,
                     startup_timeout=18, stale_after=4.5, allow_local_test=True,
                     probe_interval=1.0, capture_callback=probe)
        print("SYNTHETIC_LIVE", {k: result[k] for k in result})
        self.assertTrue(result["first_frame_success"], result)
        self.assertTrue(result["continuity_pass"], result)
        self.assertTrue(result["decoder_closed"], result)
        self.assertEqual(len(pids), 1)
        self.assertGreater(sequences[-1], sequences[0])
        self.assertGreaterEqual(result["post_first_wall_seconds"], duration)

    def test_read_only_endpoint_delivers_new_frames_then_reports_stale(self):
        import json
        from urllib.request import Request, urlopen
        from unittest.mock import patch
        import health_server as server
        import hls_reuse_trial as h

        producer=self.producer(live=True)
        self.wait_playlist(producer)
        decoder=PersistentHLSDecoder(ffmpeg=FFMPEG,stale_after=4.5,
            network_timeout=4,allow_local_test=True)
        trial=h.Trial()
        api=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
        thread=threading.Thread(target=api.serve_forever,daemon=True)
        thread.start()
        endpoint=f"http://127.0.0.1:{api.server_port}"+server.FRAME_SAMPLE_ONLY

        def sample():
            req=Request(endpoint,data=b"{}",headers={"Content-Type":"application/json",
                        "Authorization":"Bearer "+"a"*64})
            with urlopen(req,timeout=3) as resp:
                return json.load(resp)

        try:
            decoder.start(self.origin+"/index.m3u8")
            pid=decoder._proc.pid
            trial.current=dict(scope=b"test-only",end=time.time()+90,decoder=decoder)
            with patch.object(server,"TRIAL",trial), \
                 patch.dict(os.environ,{"FREEZER_FRAME_SAMPLE_PILOT":"1"}), \
                 patch.object(server,"reuse_trial_enabled",return_value=True), \
                 patch.object(server,"staging_config",return_value=("a"*64,b"dummy")), \
                 patch.object(h,"auth_request",return_value=({}, "123", 7,b"test-only")), \
                 patch.object(h,"CloudApi",side_effect=AssertionError("sampler opened camera")), \
                 patch.object(h,"STALE_SECONDS",2.0):
                found=[]
                deadline=time.monotonic()+17
                while len(found)<3 and time.monotonic()<deadline:
                    r=sample()
                    if r["status"]=="FRESH_FRAME" and (not found or
                        (r["frame_sequence"]>found[-1]["frame_sequence"] and
                         r["frame_pts_seconds"]>=found[-1]["frame_pts_seconds"]+0.9)):
                        found.append(r)
                    time.sleep(.3)
                self.assertEqual(len(found),3,decoder.summary())
                self.assertEqual(decoder._proc.pid,pid)
                self.assertIsNone(trial.worker)
                producer.terminate()
                producer.wait(timeout=4)
                deadline=time.monotonic()+10
                last=sample()
                while last["status"]=="FRESH_FRAME" and time.monotonic()<deadline:
                    time.sleep(.3)
                    last=sample()
                self.assertEqual(last["status"],"STALE_OR_NOT_READY")
                self.assertNotIn("frame_sequence",last)
                self.assertIsNone(trial.worker)
                print("E2E_ONE_DECODER_THREE_NEW_READS",[(r["frame_sequence"],r["frame_pts_seconds"]) for r in found],"AFTER_SOURCE_STOP",last["status"])
        finally:
            decoder.close()
            api.shutdown()
            api.server_close()
            thread.join(timeout=3)

    def test_finite_buffered_hls_never_passes_continuity(self):
        producer = self.producer(live=False, duration=5)
        self.assertEqual(producer.wait(timeout=12), 0)
        self.wait_playlist(producer)
        result = run(self.origin + "/index.m3u8", ffmpeg=FFMPEG, duration=5,
                     startup_timeout=8, stale_after=1.5, allow_local_test=True)
        print("SYNTHETIC_BUFFERED", result)
        self.assertTrue(result["first_frame_success"], result)
        self.assertFalse(result["continuity_pass"], result)
        self.assertTrue(result["decoder_closed"], result)
        self.assertLess(result["advancing_wall_seconds"], 3.5)

    def test_initial_playlist_404(self):
        result = run(self.origin + "/unavailable.m3u8?redacted_test_token=secret", ffmpeg=FFMPEG,
                     duration=2, startup_timeout=5, stale_after=1,
                     allow_local_test=True)
        self.assertFalse(result["first_frame_success"], result)
        self.assertFalse(result["continuity_pass"], result)
        self.assertTrue(result["decoder_closed"], result)
        self.assertNotIn("secret", repr(result))
        self.assertGreater(result["http_404_diagnostic_lines_before_first_frame"], 0)

    def tls_origin(self, name):
        cert = self.root / f"{name}.pem"
        key = self.root / f"{name}.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     partial(QuietHandler, directory=self.root))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.tls_servers.append((server, thread))
        return f"https://127.0.0.1:{server.server_port}", str(cert)

    @unittest.skipUnless(shutil.which("openssl") and shutil.which("ffmpeg"), "requires system FFmpeg and OpenSSL")
    def test_tls_rejects_untrusted_initial_playlist(self):
        producer = self.producer(live=False, duration=2)
        self.assertEqual(producer.wait(timeout=12), 0)
        self.wait_playlist(producer)
        trusted, ca_file = self.tls_origin("trusted")
        untrusted, _ = self.tls_origin("untrusted")
        trusted_result = run(trusted + "/index.m3u8", duration=1,
                             startup_timeout=6, stale_after=1, ca_file=ca_file)
        self.assertTrue(trusted_result["first_frame_success"], trusted_result)
        rejected = run(untrusted + "/index.m3u8", duration=1,
                       startup_timeout=6, stale_after=1, ca_file=ca_file)
        self.assertFalse(rejected["first_frame_success"], rejected)


if __name__ == "__main__":
    unittest.main()
