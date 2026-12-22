# Rotated reflection preprocessing experiment

No production changes or alerts. Start from the orientation candidate with
shared rotate180/horizontal crop handling. Three real stage control frames had
rotated votes 82/02/82/92, 80/00/90/90, and 83/03/83/93. CRNN-gray alone
agreed consistently with the reviewed labels, so the 8 substitution is now an
important obstacle. Horizontal and 180° correction keep the same x geometry
and flip different rows; likely illumination/shape sensitivity, not proven.

A 7-segment 8 becomes 0 when the middle G stroke is missed, and 9 when the
lower-left E stroke is missed. These are hypotheses about model behavior, not
proof of absent segments. The evaluator reports approximate normalized leading
segment samples in gray and red planes as diagnostic information only.

## Run offline in an environment with pinned model runtime

```
python -m unittest discover -s experiment/rot180_preprocessing -p 'test_*.py'
python experiment/rot180_preprocessing/evaluate.py /private/labels.jsonl --orientation both > /private/result.json
```

Manifest keys: file (relative existing JPEG in private directory), sha256
(full exact digest), label (independent two-digit visual review or null for
unreadable), split (development or holdout). Keep real images, labels, and
results private/outside Git. Deduplicate by exact bytes and split by capture
session to avoid nearly identical frames contaminating the holdout.

Compare unchanged baseline with 1–99 and 2–98 percentile clipping, red
chroma separation replacing the red plane only, gamma 0.8 or 1.2 on both
planes, and equal 5% zero borders. Each variant submits the same two chosen
planes to both models, not a majority vote or per-digit correction. Crop
detection untouched. Preserve full four-vote agreement, direct conflict veto
and legacy **reflection** candidate veto; the experiment does not implement
the separate integrated check's freshness, legacy direct OCR, or Sheets
contract, hence none of these values are live readings.

Choose one fixed preprocessing policy from a development set and test it once
on real held-out frames. Require correct recovery of the known rotated
82/80/83 examples, no newly accepted wrong values, no baseline-correct
regressions, and no false acceptance of unreadable controls. Include actual
labeled 80, 82, 83, 84, 85, 88, 90, 92, 93 if they naturally exist; do not
manipulate freezer temperature. Missing real counterexamples means the
substitution safety remains inconclusive. Synthetic controls only test
mechanics, not actual reliability. Keep strict unanimity; do not select a
variant separately by reading or expected temperature.
