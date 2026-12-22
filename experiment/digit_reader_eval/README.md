# Offline SVTR-red disagreement evaluation

This experiment changes **no** live code, configuration, camera acquisition,
alert threshold, Apps Script, or dashboard. No deployment is requested.

Production commit 29993ca logs votes in CRNN-gray, CRNN-red, SVTR-gray,
SVTR-red order. In reflected input the red channel is min-max normalized after
horizontal flip. Four frames in a 99-frame Dec 22 audit yielded
80/80/80/88; three agreeing votes do not establish ground truth. A normalized
red-channel artifact is a hypothesis, not a diagnosis. No 88-to-80 majority
override is proposed. The source model's own
[evaluation](https://github.com/Tinnci/anshin/blob/main/seven_segment_ocr/MODEL_EVALUATION.md)
also distinguishes synthetic benchmark results from deployment validation.

## Compare three alternatives offline

Baseline (unchanged production reader), percentile-clipped raw red for the
fourth vote only, and percentile-clipped R-G color separation for the fourth
vote only. The latter may erase true lit middle strokes; explicit 88 and other
middle-stroke controls are essential. Direct-first routing, direct conflicting
vote veto, and unanimous 4/4 acceptance are preserved. Results are not alarms.
No mode is automatically selected for deployment.

From repo root, using the same pinned Python dependencies and model assets:

    python -m unittest discover -s experiment/digit_reader_eval -p 'test_*.py'
    python experiment/digit_reader_eval/evaluate.py /private/labels.jsonl > /private/result.json

Each JSONL line includes e.g.
`{"file":"frames/sample.jpg","sha256":"<64 hex chars>","label":"80","split":"development"}`.
Use full SHA-256, unique actual JPEGs, relative paths within the private
manifest directory, independently reviewed two-digit labels or null
(unreadable), and a preassigned development/holdout split. No copied images
or labels in Git. The harness accepts at most 150 images, performs offline
inference, and prints test labels, votes and metrics, not raw pixels.

## Collect only from existing normal captures

The four disagreement fingerprints (c3652727cab0c75b, e600730bccbadbdd,
df94be6fe4494254, d09d9e1a7117ff2f) were observed in logs, but the private
rolling Drive JPEG no longer retains those revisions. Do not infer their true
digits from logs. With separately authorized collection, use existing normal
runner upload outputs only (no new concurrent stream, no retries or restarts)
and keep a bounded owner-only directory outside Git: up to 60 unique 640x360
images or 24 hours, whichever comes first. Associate full SHA256, camera time,
and current per-model votes; retain disagreement cases plus randomly sampled
ordinary controls and unreadable images. Label without looking at predictions;
if two reviewers disagree, use null. Split by capture session/day to avoid
near-duplicate leakage. Keep all available relevant 80/88 and 82/85/83/81/84
examples, but do not manipulate freezer temperature to create a missing class.
Missing natural 88 examples means 88-to-80 safety is not established.

Assess correct recovery of baseline rejects, false acceptance of unreadable
images, wrong accepted digits, baseline-correct regressions, and confusion
between 80 and 88 on held-out real frames (not synthetic mechanics fixtures).
A candidate must not introduce wrong accepted digits, unreadable acceptance,
or baseline-correct regressions. Insufficient observed classes or too-small
sample = inconclusive; this is not independent temperature validation.
Existing freshness, fingerprints, legacy conflict veto, and advisory-only
status remain unchanged. Delete private transient collection after evaluation
per owner's retention policy.
