# Bounded alignment-drift recovery candidate

Baseline: `9631d99eee8ac6f05e776b8fcdbc6f2fc5a5e475`. Experimental branch only.

Two private original 640×360 camera frames were inspected: an older saved calibration and a later failing observation. Relative to that older calibration, the failing panel registers at dx −1, dy +24 pixels. The baseline search stops at dy +16, producing ALIGNMENT_FAILED (score .6877). The candidate recovers ALIGNMENT_OK (score .8440, minimum anchor .7975, ambiguity margin .0628). The deployed Script Properties reference was not read, so equivalence with the exact live enrollment remains unverified. The earlier successful observation is not retained in the rolling JPEG's revision history.

Changes:

- Bounded translation search expands from ±24/±16 to ±32/±32 pixels. Scale remains .94–1.06, rotation ±3°, score ≥.83, every anchor ≥.72, ambiguity margin ≥.035. Large movement still fails. Ranking remains batched at 128 candidates.
- If the nominal aligned digit pair is uncertain, inspect the eight neighboring one-pixel crops. Recovery requires at least two adjacent confident pairs agreeing on one value and no confident competing value. Digit fit/contrast/margin thresholds are unchanged. A confident nominal pair is returned unchanged. Selected-crop diagnostic metrics follow the selected crop.
- Completed captures now record alignment, diagnostic, clock or digit failures instead of NO_ERROR, even when network transport recovered successfully. Transport outcome metadata remains independent.

Verification: 26 Python tests passed; 9 Apps Script diagnostic checks and 18 monitoring-policy checks passed. This includes blank frames, blocked anchors, unrelated texture/noise, excessive displacement, conflicting crop hypotheses, one lucky crop, stale/future/repeated timestamps and unavailable readings. Byte compilation and diff checks passed. The incident frame's recovered candidate agrees with visual review; the older frame's original candidate is preserved. Private images, reference payloads, credentials and real temperature values are excluded from repository evidence.

`alignment-drift-verification.json` contains source-independent alignment outcomes and a three-run median timing comparison on this development host. The wider search increases work; it is not a speed improvement or physical-device benchmark. Two real frames and synthetic tests do not establish broad real-world OCR accuracy.

No snapshot capture, calibration enrollment, Script Property, notification, trigger, source spreadsheet, production branch or deployment was changed. `validated=false`, `reading=null`, clock freshness, unique-frame requirements and rejection of uncertain readings remain intact. Historical frames were evaluated offline and were not submitted as current observations.

Bridge request `coldwatch_alignment_incident_20261209_d01` completed read-only context recovery (SHA-256 `2fd1df97424c64e6d036d936aa18a3011fb36c57c4adf6082fbb86c730ec8a4c`). The managed lane remains read-only; no shell/device/write restriction was bypassed. This receipt is not a deployed-runtime acceptance result.

Activation remains pending: deploy the reviewed Python backend and Apps Script change through an authorized deployment path, then verify the actual installed reference against a fresh frame, signed advisory display, unavailable handling and alert policy. Do not change reference enrollment or loosen thresholds automatically. Roll back the two Python source files and Apps Script file to the baseline above if acceptance fails.
