# Incident investigation acceptance — 2026-12-08 PHT

Tested revision: `30aad759308f100b8c74be94d0c54333b5566f98`. Rollback checkpoint: `8cb74f3c619fba39b51b2bef634bb8f522dd56dd`.

Bridge discovery receipt: `coldwatch_v2_incident_inventory_20261208_p06` (exit 0). Local checkout 67935d9f8ac646bb991fad3739fe195323979d00 is older than remote; tracked working tree clean, installed dependencies three, gsap, vite, playwright-core and /usr/bin/chromium. No local checkout mutation or dependency installation.

Bridge acceptance receipt: `coldwatch_v2_incident_acceptance_20261208_p07` (completed, exit 0, no timeout or truncation).

```text
# tests 17
# pass 17
# fail 0
TRIAGE_BROWSER_PASS cases=26 viewports=390,1024 synthetic_only=true
INCIDENT_BROWSER_PASS cases=22 viewports=390,1024 synthetic_only=true
```

8 new model tests cover no markers, repeated starts, recorded recovery, missing boundaries, overlapping incident families, contradictory or duplicate timestamps, gap detection, no historical threshold reconstruction, and bounded timeline endpoint retention. Browser scenarios cover unpaired loss/recovery, stale/no marker, paired marker interval, gaps, exact start/end evidence, snapshot matching and rejection, retained disclosure during refresh, spatial Alerts DOM integration and no page errors or horizontal document overflow at both widths. Existing 9 unit and 26 browser triage checks pass. No new RPCs, backend, alert, authentication, asset or production changes.

Generated Index.html uses the same reviewed production engine payload, unchanged byte-for-byte. Shared triage packager injects incident presentation for future builds. Exact candidate tested from isolated temporary files with existing local dependencies. No fresh Three.js rebuild or production deployment. 

Reproduce from webapp/coldwatch/spatial with dependencies installed: node --test tests/triage.test.mjs tests/incidents.test.mjs; node tests/triage-browser.mjs; node tests/incidents-browser.mjs. CHROMIUM_PATH may be set.

Limitations: incident sequences are derived only from explicit recorded marker codes, not formal incident records. An unmarked unavailable period may not have a sequence. Current cadence flags gaps, not historical configuration or physical downtime. Marker interval is elapsed time between recorded markers, not measured freezer outage. The existing feed retains a single saved snapshot. Timeline presents up to 12 sequences and 40 relevant entries per sequence. New controller HTML Service transformation, real Android GPU/touch, visual spatial clipping and actual staging deployment remain unverified. No professional decorative asset redesign in this bounded utility-first pass.
