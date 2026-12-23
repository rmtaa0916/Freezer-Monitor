"""Isolated, filesystem-level retention tests. No camera/network calls."""
import gzip
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import ha_capture_trace as trace


class TraceRetentionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"trace.jsonl"
        self.now=int(time.time())

    def record(self,n,*,started=None):
        return {"started_utc":self.now if started is None else started,
                "duration_ms":1500+n,"cycle_id":f"{n:032x}",
                "events":[{"stage":"submit","at_ms":1200,"outcome":"ok",
                           "duration_ms":900,"http_status":200},
                          {"stage":"cycle","at_ms":1500,"outcome":"ok"}]}

    def records(self):
        return list(trace.iter_cycles(self.path,since=self.now-8*86400,until=self.now+60))

    def write_private(self,path,data):
        path.write_bytes(data)
        path.chmod(0o600)

    def test_active_legacy_reader_and_rotation_keeps_7_days(self):
        # A legacy active record has no ID; its sanitized identity is stable
        # before and after atomic migration.
        legacy=self.record(1,started=self.now-7*86400+5)
        legacy.pop("cycle_id")
        self.write_private(self.path,(json.dumps(legacy)+"\n").encode())
        legacy_id=self.records()[0]["cycle_id"]
        with patch.object(trace,"MAX_BYTES",800):
            for i in range(2,21):
                trace._persist_record(self.path,self.record(i,started=self.now-(20-i)*3600))
            rec=self.records()
        self.assertEqual(len(rec),20)
        self.assertEqual(len({r["cycle_id"] for r in rec}),20)
        self.assertIn(legacy_id,{r["cycle_id"] for r in rec})
        self.assertTrue(list(self.path.parent.glob("*.jsonl.gz")))
        self.assertTrue(self.path.is_file())
        self.assertTrue(all(r["capture_outcome"]=="delivered" for r in rec))

    def test_age_prunes_archives_but_preserves_recent_records(self):
        old=self.record(1,started=self.now-8*86400)
        fresh=self.record(2,started=self.now-6*86400)
        old_name=self.path.with_name(f"{self.path.name}.archive.{old['started_utc']:012d}.{old['started_utc']:012d}.{'a'*32}.jsonl.gz")
        new_name=self.path.with_name(f"{self.path.name}.archive.{fresh['started_utc']:012d}.{fresh['started_utc']:012d}.{'b'*32}.jsonl.gz")
        for p,rec in [(old_name,old),(new_name,fresh)]:
            self.write_private(p,gzip.compress((json.dumps(rec)+"\n").encode()))
        trace._persist_record(self.path,self.record(3))
        self.assertFalse(old_name.exists())
        self.assertTrue(new_name.exists())
        rec=self.records()
        self.assertEqual({r["cycle_id"] for r in rec},{f"{n:032x}" for n in (2,3)})
        active=json.loads(self.path.read_text())
        self.assertEqual(active["archives_evicted_age"],1)

    def test_disk_cap_priority_visible_and_oldest_first(self):
        # Small real compressed budget forces rotation eviction; reserve
        # guards active+temporary file size, not only the archive directory.
        with patch.object(trace,"MAX_BYTES",800),patch.object(trace,"MAX_RECORD_BYTES",4096), \
                patch.object(trace,"MAX_TOTAL_BYTES",800+4096+64*1024+1200):
            for i in range(1,41):
                trace._persist_record(self.path,self.record(i,started=self.now-60*(40-i)))
            archives=trace._archive_files(self.path)
            self.assertLessEqual(sum(x[3] for x in archives),trace._archive_budget())
            size=sum(p.stat().st_size for p in self.path.parent.iterdir() if p.is_file())
            self.assertLessEqual(size,trace.MAX_TOTAL_BYTES)
            rec=self.records()
        ids={r["cycle_id"] for r in rec}
        self.assertIn(f"{40:032x}",ids)
        self.assertNotIn(f"{1:032x}",ids)
        self.assertLess(len(ids),40)
        self.assertTrue(any(r.get("archives_evicted_cap",0)>0 for r in rec))

    def test_corrupt_active_salvages_valid_lines_and_never_copies_secrets(self):
        good=self.record(1)
        good.update(auth_token="RAW_SECRET",image="JPEG_BINARY",url="https://SIGNED_SECRET")
        good["events"][0].update(url="https://SIGNED_SECRET",headers={"Authorization":"RAW_SECRET"},
                                  response=b"JPEG_BINARY".decode(),error="RAW_SECRET")
        good["events"].append({"stage":"RAW_SECRET","at_ms":1})
        raw=(json.dumps(good)+"\nnot-json RAW_SECRET\n{partial RAW_SECRET").encode()
        self.write_private(self.path,raw)
        trace._persist_record(self.path,self.record(2))
        rec=self.records()
        self.assertEqual({r["cycle_id"] for r in rec},{f"{n:032x}" for n in (1,2)})
        sanitized=json.dumps(rec)
        self.assertNotIn("RAW_SECRET",sanitized)
        self.assertNotIn("SIGNED_SECRET",sanitized)
        self.assertNotIn("JPEG_BINARY",sanitized)
        for p in self.path.parent.glob("*.jsonl.gz"):
            contents=gzip.decompress(p.read_bytes())
            self.assertNotIn(b"RAW_SECRET",contents)
            self.assertNotIn(b"SIGNED_SECRET",contents)
            self.assertNotIn(b"JPEG_BINARY",contents)
        self.assertNotIn(b"RAW_SECRET",self.path.read_bytes())

    def test_corrupt_gzip_and_active_invalid_line_do_not_break_reader(self):
        archive=self.path.with_name(f"{self.path.name}.archive.{self.now:012d}.{self.now:012d}.{'c'*32}.jsonl.gz")
        self.write_private(archive,b"invalid gzip RAW_SECRET")
        self.write_private(self.path,b"bad-json\n"+(json.dumps(self.record(2))+"\n").encode())
        self.assertEqual([r["cycle_id"] for r in self.records()],[f"{2:032x}"])

    def test_failed_rename_never_truncates_active_or_leaves_temp(self):
        trace._persist_record(self.path,self.record(1))
        before=self.path.read_bytes()
        with patch.object(trace,"MAX_BYTES",256),patch.object(trace.os,"replace",side_effect=OSError("test")):
            with self.assertRaises(OSError):
                trace._persist_record(self.path,self.record(2))
            # A trace write failure cannot hide or replace capture exceptions.
            with self.assertRaisesRegex(ValueError,"original capture failure"),trace.cycle(self.path,enabled=True):
                raise ValueError("original capture failure")
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse(list(self.path.parent.glob("*.rotating.*.tmp")))

    def test_crash_after_rename_before_truncate_deduplicates(self):
        trace._persist_record(self.path,self.record(1))
        before=self.path.read_bytes()
        with patch.object(trace,"MAX_BYTES",256),patch.object(trace.os,"ftruncate",side_effect=OSError("simulated crash")):
            with self.assertRaises(OSError):
                trace._persist_record(self.path,self.record(2))
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(len(list(self.path.parent.glob("*.jsonl.gz"))),1)
        self.assertEqual([r["cycle_id"] for r in self.records()],[f"{1:032x}"])
        with patch.object(trace,"MAX_BYTES",256):
            trace._persist_record(self.path,self.record(2))
        self.assertEqual({r["cycle_id"] for r in self.records()},{f"{n:032x}" for n in (1,2)})

    def test_symlink_and_permission_invalid_files_refused(self):
        target=self.path.with_name("target")
        self.write_private(target,b"untouched")
        self.path.symlink_to(target)
        with trace.cycle(self.path,enabled=True):
            trace.note("session",session_attempt=1)
        self.assertEqual(target.read_bytes(),b"untouched")
        self.assertEqual(self.records(),[])
        self.path.unlink()
        self.write_private(self.path,b"original")
        self.path.chmod(0o644)
        with trace.cycle(self.path,enabled=True):
            trace.note("session",session_attempt=1)
        self.assertEqual(self.path.read_bytes(),b"original")
        self.assertEqual(self.records(),[])
        self.path.unlink()
        lock=self.path.with_name(self.path.name+".lock")
        lock.unlink(missing_ok=True)
        lock.symlink_to(target)
        with trace.cycle(self.path,enabled=True):
            trace.note("session")
        self.assertFalse(self.path.exists())
        self.assertEqual(target.read_bytes(),b"untouched")

    def test_directory_and_archive_symlink_refused(self):
        target=self.path.with_name("source")
        self.write_private(target,gzip.compress((json.dumps(self.record(1))+"\n").encode()))
        archive=self.path.with_name(f"{self.path.name}.archive.{self.now:012d}.{self.now:012d}.{'d'*32}.jsonl.gz")
        archive.symlink_to(target)
        self.assertEqual(self.records(),[])
        self.path.parent.chmod(0o755)
        try:
            with trace.cycle(self.path,enabled=True):
                trace.note("session")
            self.assertFalse(self.path.exists())
        finally:
            self.path.parent.chmod(0o700)
        self.assertTrue(archive.is_symlink())
        self.assertTrue(target.exists())

    def test_event_cap_and_outcomes_are_explicit(self):
        with patch.object(trace,"MAX_EVENTS",3),trace.cycle(self.path,enabled=True):
            for _ in range(10):
                trace.note("session",session_attempt=1)
        rec=json.loads(self.path.read_text())
        self.assertEqual(len(rec["events"]),3)
        self.assertGreater(rec["events_dropped"],0)
        self.assertEqual(rec["events"][-1]["stage"],"cycle")
        self.assertEqual(rec["events"][-1]["outcome"],"ok")
        self.assertEqual(rec["capture_outcome"],"unknown")
        self.path.unlink()
        with trace.cycle(self.path,enabled=True):
            try:
                with trace.span("submit"):
                    raise ValueError("RAW_SECRET")
            except ValueError:
                pass
        rec=json.loads(self.path.read_text())
        self.assertEqual(rec["capture_outcome"],"failed")
        self.assertEqual(rec["cycle_outcome"],"ok")
        self.assertNotIn("RAW_SECRET",self.path.read_text())

if __name__=="__main__":
    unittest.main()
