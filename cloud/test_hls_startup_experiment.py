import io
import unittest
from urllib.error import HTTPError

from hls_startup_experiment import (
    NoRedirect, Observation, ReadinessError, get_playlist_prefix, wait_for_playlist,
)

URL = "https://sg.example.livestreaming.io.mi.com/stream.m3u8?b=%2F%2b&a=1&a=2"


class FakeTime:
    def __init__(self):
        self.value = 0
    def now(self):
        return self.value
    def sleep(self, seconds):
        self.value += seconds


class Response(io.BytesIO):
    status = 200
    headers = {"Age": "2"}


class StartupTest(unittest.TestCase):
    def replay(self, responses):
        fake = FakeTime()
        calls, samples = [], []
        iterator = iter(responses)
        def probe(url, timeout):
            calls.append((fake.now(), url, timeout))
            return next(iterator)
        def wait():
            return wait_for_playlist(URL, probe=probe, clock=fake.now, sleep=fake.sleep,
                                     observe=lambda **v: samples.append(v))
        return wait, calls, samples

    def test_404_then_ready_keeps_exact_url(self):
        wait, calls, samples = self.replay([Observation(404), Observation(404, age=2), Observation(200, True)])
        wait()
        self.assertEqual([v[0] for v in calls], [0, 1, 3])
        self.assertTrue(all(v[1] == URL for v in calls))
        self.assertEqual([v["http_status"] for v in samples], [404, 404, 200])
        self.assertEqual(set(samples[0]), {"attempt", "http_status", "elapsed_ms", "age"})
        self.assertEqual(samples[1]["age"], 2)

    def test_already_ready_does_not_sleep(self):
        wait, calls, _ = self.replay([Observation(200, True)])
        wait()
        self.assertEqual([row[0] for row in calls], [0])

    def test_persistent_404_stops_at_five(self):
        wait, calls, _ = self.replay([Observation(404)] * 5)
        with self.assertRaisesRegex(ReadinessError, "^UPSTREAM_NOT_FOUND$"):
            wait()
        self.assertEqual([v[0] for v in calls], [0, 1, 3, 6, 10])
        self.assertTrue(all(0 < v[2] <= 2 for v in calls))

    def test_other_outcomes_fail_without_retry(self):
        for status, label in [(200, "STREAM_FORMAT_INVALID"), (403, "UPSTREAM_ACCESS_REJECTED"),
                              (401, "UPSTREAM_ACCESS_REJECTED"), (429, "UPSTREAM_RATE_LIMIT"),
                              (302, "PLAYLIST_REDIRECT_BLOCKED"), (503, "UPSTREAM_UNAVAILABLE")]:
            with self.subTest(status=status):
                wait, calls, _ = self.replay([Observation(status)])
                with self.assertRaisesRegex(ReadinessError, "^"+label+"$"):
                    wait()
                self.assertEqual(len(calls), 1)

    def test_get_sends_signed_url_unchanged_and_reads_only_prefix(self):
        class Opener:
            def open(self, request, timeout):
                self.seen = request.get_full_url()
                self.method = request.get_method()
                self.timeout = timeout
                self.headers = request.headers
                return Response(b"#EXTM3U\n" + b"x" * 2000)
        opener = Opener()
        self.assertEqual(get_playlist_prefix(URL, 1, opener=opener), Observation(200, True, 2))
        self.assertEqual((opener.seen, opener.method, opener.timeout), (URL, "GET", 1))
        standard = dict(opener.headers)
        get_playlist_prefix(URL, 1, opener=opener, revalidate=True)
        self.assertEqual(opener.seen, URL)
        self.assertEqual(opener.headers, {**standard, "Cache-control": "no-cache"})

    def test_404_body_not_read_and_age_sanitized(self):
        class Opener:
            def open(self, request, timeout):
                raise HTTPError(URL, 404, "secret error body", {"Age": "2 xyz"}, io.BytesIO(b"ignored"))
        self.assertEqual(get_playlist_prefix(URL, 1, opener=Opener()), Observation(404))

    def test_redirect_denied(self):
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, None, {}, "https://example.org/"))

    def test_deadline_no_decode_when_probe_runs_too_long(self):
        fake = FakeTime()
        def probe(url, timeout):
            fake.value = 13
            return Observation(200, True)
        with self.assertRaisesRegex(ReadinessError, "^UPSTREAM_TIMEOUT$"):
            wait_for_playlist(URL, probe=probe, clock=fake.now, sleep=fake.sleep)


if __name__ == "__main__":
    unittest.main()
