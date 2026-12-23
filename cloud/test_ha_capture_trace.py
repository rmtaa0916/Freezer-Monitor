import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import ha_capture_trace as trace
from ha_shadow_worker import fetch_hls_transport_stream, fetch_jpeg
from test_ha_shadow_worker import Response

ROOT="https://sg16.livestreaming.io.mi.com/hlstranscoder/root.m3u8?signature=SECRET"

class Opener:
    def __init__(self, outcomes):
        self.outcomes=iter(outcomes)
        self.calls=0
    def open(self, req, timeout):
        self.calls+=1
        val=next(self.outcomes)
        if isinstance(val,Exception):
            raise val
        return Response(val)

def missing():
    return urllib.error.HTTPError(ROOT,404,"SECRET_URL_OR_TOKEN",{},None)

class TraceTests(unittest.TestCase):
    def test_exact_stage_for_404_and_preserved_retry_error(self):
        cases=[
            ([], "initial_playlist"),
            ([b"#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1000\nchild.m3u8\n"],"variant_playlist"),
            ([b"#EXTM3U\n#EXTINF:2,\nclip.ts\n"],"media_segment"),
        ]
        for bodies,kind in cases:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                p=Path(d)/"trace.jsonl"; opener=Opener(bodies+[missing()])
                with self.assertRaisesRegex(ValueError,"HA_HLS_UPSTREAM_404"),trace.cycle(p,enabled=True):
                    fetch_hls_transport_stream(ROOT,opener=opener)
                self.assertEqual(opener.calls,len(bodies)+1)
                record=json.loads(p.read_text())
                errors=[e for e in record["events"] if e["stage"]=="hls_get" and e["outcome"]=="error"]
                self.assertEqual(len(errors),1)
                self.assertEqual(errors[0]["requested_kind"],kind)
                self.assertEqual(errors[0]["http_status"],404)
                self.assertNotIn("SECRET",p.read_text())
                self.assertNotIn("https",p.read_text())

    def test_urlerror_category_without_sensitive_payload(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl"
            with self.assertRaises(urllib.error.URLError),trace.cycle(p,enabled=True):
                fetch_hls_transport_stream(ROOT,opener=Opener([urllib.error.URLError(TimeoutError("SECRET"))]))
            record=json.loads(p.read_text())
            e=next(e for e in record["events"] if e["stage"]=="hls_get" and e["outcome"]=="error")
            self.assertEqual(e["network_error"],"TimeoutError")
            self.assertNotIn("SECRET",p.read_text())

    def test_disabled_mode_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl"
            with trace.cycle(p,enabled=False):
                trace.note("session",session_attempt=1)
            self.assertFalse(p.exists())

    def test_permission_guard_does_not_swallow_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl";p.write_text("original");p.chmod(0o644)
            with self.assertRaises(ValueError), trace.cycle(p,enabled=True):
                raise ValueError("test")
            self.assertEqual(p.read_text(),"original")

    def test_record_size_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl";p.write_text("x"*1000);p.chmod(0o600)
            with patch.object(trace,"MAX_BYTES",1024),trace.cycle(p,enabled=True):
                for _ in range(100):trace.note("session", session_attempt=1)
            # Hard cap on event count prevents unbounded record even if one cycle exceeds test cap.
            self.assertLessEqual(len(json.loads(p.read_text())["events"]),trace.MAX_EVENTS)

    def test_same_session_retry_unchanged(self):
        calls=[];stops=[]
        def cap(url,now=None):
            calls.append(url)
            if len(calls)==1:raise ValueError("HA_HLS_UPSTREAM_404")
            return 1,b"jpeg"
        with tempfile.TemporaryDirectory() as d:
            with trace.cycle(Path(d)/"trace.jsonl",enabled=True):
                result=fetch_jpeg(url_refresh=lambda:ROOT,capture=cap,pause=lambda _:None,stop=lambda:stops.append(1))
            rec=json.loads((Path(d)/"trace.jsonl").read_text())
        self.assertEqual(result,(1,b"jpeg"))
        self.assertEqual(calls,[ROOT,ROOT]);self.assertEqual(stops,[1])
        timings=[e for e in rec["events"] if e["stage"]=="attempt" and e["outcome"]=="start"]
        self.assertEqual([e["stream_attempt"] for e in timings],[1,2])
        self.assertTrue(all(e["session_attempt"]==1 for e in timings))

if __name__=="__main__":unittest.main()
