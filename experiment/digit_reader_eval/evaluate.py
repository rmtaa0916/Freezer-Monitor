"""Offline-only reflected digit-reader comparison; does not call the camera or write Sheets.

Run from repository root: python experiment/digit_reader_eval/evaluate.py PRIVATE_MANIFEST.jsonl
The manifest and image files must remain private and outside the repository.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import re
import sys

VARIANTS = ("baseline", "svtr_red_p02_p98", "svtr_red_minus_green_p02_p98")


def strict(votes):
    if len(votes) == 4 and isinstance(votes[0], str) and re.fullmatch(r"[0-9]{2}", votes[0]) and votes[0] != "00" and all(v == votes[0] for v in votes):
        return votes[0]
    return None


def reflected_candidate(direct_votes, reflected_votes):
    candidate = strict(reflected_votes)
    if candidate is None or any(v is not None and v != candidate for v in direct_votes):
        return None
    return candidate


def robust_plane(plane):
    import numpy as np
    g = plane.astype(np.float32)
    lo, hi = np.percentile(g, [2, 98])
    if not np.isfinite(lo + hi) or hi - lo < 1.0:
        return np.zeros(g.shape, np.uint8)
    return (np.clip((g - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)


def manifest_samples(path, max_samples=150):
    root = path.resolve().parent
    seen = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            if len(seen) >= max_samples:
                raise ValueError("sample limit")
            row = json.loads(line)
            if set(row) != {"file", "sha256", "label", "split"}:
                raise ValueError("manifest schema")
            label, split, expected = row["label"], row["split"], row["sha256"]
            if label is not None and (not isinstance(label, str) or not re.fullmatch(r"[0-9]{2}", label)):
                raise ValueError("label must be two independently reviewed digits or null")
            if split not in ("development", "holdout") or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise ValueError("split or SHA256")
            relative = Path(row["file"])
            if relative.is_absolute():
                raise ValueError("absolute path")
            image = (root / relative).resolve()
            if root not in image.parents or not image.is_file() or image.stat().st_size > 1_000_000:
                raise ValueError("unsafe image path or size")
            raw = image.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if expected != digest or digest in seen:
                raise ValueError("image hash mismatch or duplicate")
            seen.add(digest)
            yield {"sha256": digest, "label": label, "split": split}, raw


def run_frame(raw, reference, sessions):
    from segment_shadow import _decode
    from segment_geometry import rectify
    from segment_reader import agree, infer, read_panel
    from segment_reflected import reflected_crop, reflected_votes

    image = _decode(raw)
    panel, _ = rectify(image, reference)
    direct = read_panel(panel, sessions)
    direct_consensus = agree(direct)
    if direct_consensus is not None:
        # Current code chooses internal agreement on direct path first; strict
        # advisory subsequently rejects partial votes. Never bypass that behavior.
        return {k: {"source": "direct", "votes": list(direct), "candidate": strict(direct)}
                for k in VARIANTS}
    baseline = reflected_votes(image, sessions)
    patch = reflected_crop(image)
    if baseline is None or patch is None:
        return {k: {"source": "unaligned", "votes": list(direct), "candidate": None}
                for k in VARIANTS}
    votes = {
        "baseline": baseline,
        "svtr_red_p02_p98": (*baseline[:3], infer(sessions[1], robust_plane(patch[:, :, 2]))),
        "svtr_red_minus_green_p02_p98": (*baseline[:3], infer(sessions[1], robust_plane(
            patch[:, :, 2].astype("int16") - patch[:, :, 1].astype("int16")))),
    }
    return {k: {"source": "reflection", "votes": list(v),
                "candidate": reflected_candidate(direct, v)} for k, v in votes.items()}


def summarize(rows):
    by_split = {}
    for split in ("development", "holdout"):
        counts = {k: Counter() for k in VARIANTS}
        for row in rows:
            if row["split"] != split:
                continue
            truth = row["label"]
            baseline = row["results"]["baseline"]["candidate"]
            for k, v in row["results"].items():
                c, pred = counts[k], v["candidate"]
                c["total"] += 1
                c["accepted" if pred is not None else "rejected"] += 1
                if pred is not None:
                    c["correct" if pred == truth else ("false_accept_unreadable" if truth is None else "wrong")] += 1
                    if truth == "80":
                        c["80_as_88" if pred == "88" else "80_other"] += 1
                    if truth == "88":
                        c["88_as_80" if pred == "80" else "88_other"] += 1
                if baseline is None and pred is not None and pred == truth:
                    c["correctly_recovered"] += 1
                if baseline is not None and baseline == truth and pred != truth:
                    c["baseline_correct_regressions"] += 1
        by_split[split] = {k: dict(c) for k, c in counts.items()}
    return by_split


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cloud"))
    from segment_shadow import _load
    reference, sessions = _load()
    rows = []
    for meta, raw in manifest_samples(args.manifest):
        rows.append({**meta, "results": run_frame(raw, reference, sessions)})
    print(json.dumps({"offline_only": True, "validated": False, "alert_eligible": False,
                      "summary": summarize(rows), "samples": rows}, indent=2))
    if not rows:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
