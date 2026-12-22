import hashlib
import json
from pathlib import Path
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import sys
import types

from evaluate import manifest_samples, reflected_candidate, strict, summarize, VARIANTS, robust_plane, run_frame


class Mechanics(unittest.TestCase):
    def test_strict_rejects_disagreement_abstention_and_zero(self):
        self.assertEqual(strict(("80",) * 4), "80")
        for votes in (("80", "80", "80", "88"), ("80", "80", "80", None),
                      ("00",) * 4, ("８０",) * 4, ("8",) * 4, (None,) * 4):
            self.assertIsNone(strict(votes))

    def test_direct_conflict_veto(self):
        self.assertEqual(reflected_candidate((None,) * 4, ("80",) * 4), "80")
        self.assertIsNone(reflected_candidate(("88", None, None, None), ("80",) * 4))
        self.assertIsNone(reflected_candidate((None,) * 4, ("80", "80", "80", "88")))

    def test_manifest_hash_and_duplicates(self):
        b = b"synthetic bytes"
        row = dict(file="x.jpg", sha256=hashlib.sha256(b).hexdigest(), label="80", split="holdout")
        m = Path("/private/labels.jsonl")
        with patch.object(Path, "resolve", lambda p: p), patch.object(Path, "is_file", return_value=True), \
             patch.object(Path, "stat", return_value=SimpleNamespace(st_size=len(b))), \
             patch.object(Path, "read_bytes", return_value=b), patch.object(Path, "open") as mock_open:
            mock_open.return_value = StringIO(json.dumps(row) + "\n")
            self.assertEqual(list(manifest_samples(m))[0][1], b)
            mock_open.return_value = StringIO((json.dumps(row) + "\n") * 2)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                list(manifest_samples(m))
            row["sha256"] = "0" * 64
            mock_open.return_value = StringIO(json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                list(manifest_samples(m))
            row["file"] = "/outside.jpg"
            mock_open.return_value = StringIO(json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValueError, "absolute"):
                list(manifest_samples(m))

    def test_summary_regression_and_false_accepts(self):
        def row(truth, baseline, candidate):
            return {"label": truth, "split": "holdout", "results": {
                k: {"candidate": baseline if k == "baseline" else candidate} for k in VARIANTS}}
        counts = summarize([row("80", None, "80"), row("88", "88", "80"),
                            row(None, None, "80")])["holdout"][VARIANTS[1]]
        self.assertEqual(counts["correctly_recovered"], 1)
        self.assertEqual(counts["wrong"], 1)
        self.assertEqual(counts["88_as_80"], 1)
        self.assertEqual(counts["baseline_correct_regressions"], 1)
        self.assertEqual(counts["false_accept_unreadable"], 1)
        self.assertEqual(counts["total"], 3)

    def test_variant_only_replaces_fourth_vote(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy unavailable")
        from unittest.mock import Mock
        modules = {
            "segment_shadow": types.SimpleNamespace(_decode=lambda raw: None),
            "segment_geometry": types.SimpleNamespace(rectify=lambda a,b: (None, "ALIGNED")),
            "segment_reader": types.SimpleNamespace(agree=lambda v: None,
                infer=Mock(return_value="80"), read_panel=Mock(return_value=(None,) * 4)),
            "segment_reflected": types.SimpleNamespace(
                reflected_crop=lambda a: np.arange(300, dtype=np.uint8).reshape(10,10,3),
                reflected_votes=lambda a,b: ("80","80","80","88")),
        }
        with patch.dict(sys.modules, modules):
            out = run_frame(b"synthetic", None, ["CRNN", "SVTR"])
            self.assertIsNone(out["baseline"]["candidate"])
            self.assertEqual(out[VARIANTS[1]]["candidate"], "80")
            self.assertEqual(out[VARIANTS[1]]["votes"], ["80"] * 4)
            self.assertEqual(modules["segment_reader"].infer.call_count, 2)
            self.assertTrue(all(x.args[0] == "SVTR" for x in modules["segment_reader"].infer.call_args_list))
            modules["segment_reader"].read_panel.return_value = ("88", None, None, None)
            out = run_frame(b"synthetic", None, ["CRNN", "SVTR"])
            self.assertTrue(all(x["candidate"] is None for x in out.values()))
            modules["segment_reader"].agree = lambda v: "88"
            modules["segment_reader"].read_panel.return_value = ("88",) * 4
            out = run_frame(b"synthetic", None, ["CRNN", "SVTR"])
            self.assertTrue(all(x["source"] == "direct" and x["candidate"] == "88" for x in out.values()))
            self.assertEqual(modules["segment_reader"].infer.call_count, 4)

    def test_robust_plane(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy unavailable")
        self.assertFalse(robust_plane(np.full((10, 10), 100)).any())
        a = np.arange(100, dtype=np.int16).reshape((10, 10))
        a[0, 0] = -500
        a[9, 9] = 1000
        b = robust_plane(a)
        self.assertEqual((b.min(), b.max(), b.dtype), (0, 255, np.dtype("uint8")))
        self.assertGreater(b[7, 5], b[2, 5])


if __name__ == "__main__":
    unittest.main()
