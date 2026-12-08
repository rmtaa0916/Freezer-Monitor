# Utility-first alert triage acceptance

Date: 2026-12-08 (Asia/Manila)

Tested application commit: `dd67c7a29a5096e378138d4074d4f779c259b02f`

Rollback reference (previous experimental head): `3da53799ace6f7bfae51e36096e78815aab6c305`

Bridge receipt: `coldwatch_v2_triage_final_acceptance_20261208_p05`, completed, exit code 0, no timeout or truncation.

```text
# tests 9
# pass 9
# fail 0
TRIAGE_BROWSER_PASS cases=26 viewports=390,1024 synthetic_only=true
```

## Scope and results

- Overview triage in both 2D and spatial presentation: exact current display digits, record timestamp and elapsed age, existing freshness/availability status, configured threshold and threshold comparison, most relevant event/check plus latest recorded update when distinct.
- Read-only evidence dialog for latest check, event list, and reading history. Snapshot requires exact matching log timestamp, fingerprint, completed capture, unambiguous row and a bounded Base64 field. The existing server supplies the saved JPEG; no new historical image store. Previously selected observation remains distinct from a later feed refresh; current image is not substituted.
- Synthetic browser acceptance: normal, threshold reached, stale, unavailable, monitoring recovery, disconnected feed, event/reading evidence, latest recorded update, image match/mismatch, selection retained during feed change, spatial Overview and Alerts DOM integration, no horizontal document overflow or page errors at 390 and 1024 CSS pixel widths.
- Existing protected spatial engine is byte-for-byte unchanged. Production backend, authentication, alert behavior and production branch remain unchanged.

## Reproduction

From `webapp/coldwatch/spatial` with the existing pinned dependencies installed, run `node --test tests/triage.test.mjs` and `node tests/triage-browser.mjs` (set CHROMIUM_PATH if needed). The browser test uses generated Index.html and a synthetic google.script.run stub. The committed generated artifact was produced by applying the shared triage packager to the already-reviewed production HTML; no fresh Three.js bundle rebuild was required. The standard packaging script includes the same triage step for future builds.

## Release gates still open

Actual Apps Script redeployment of this candidate and the HTML Service transformation of the new triage controller have not been tested. Headless graphics tests exercise the spatial API/DOM, not successful hardware rendering. Physical Android GPU rendering, visual clipping inside spatial panels, touch behavior and performance remain to be checked. Only one saved snapshot is available in the existing feed. The displayed digits are unsigned camera observations, not independently validated temperatures. No historical threshold reconstruction or invented telemetry is performed. Current threshold is not used to claim past notification decisions. No production promotion is implied.
