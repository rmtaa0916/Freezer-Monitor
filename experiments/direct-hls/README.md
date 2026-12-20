# Direct Xiaomi HLS startup: bounded manual A/B experiment

**Branch only.** No live or production changes, deployment, alerts, schedule changes, or Home Assistant changes are needed to build or test this branch. Do not enable this flag on production.

## Evidence and hypothesis

Xiaomi can return a signed HLS URL while the top-level manifest returns 404. Prior tests reproduced this outside Render and through about 27 seconds on one attempt. Prior persistent-branch experiments already implemented same-link readiness waits and cache revalidation arms; neither establishes a reliable fix. HLS defines a manifest starting with `#EXTM3U`; HTTP allows a 404 to be cached, so a negative cached response is possible, not proven.

- HLS: https://datatracker.ietf.org/doc/html/rfc8216#section-4.1
- HTTP 404: https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.5
- Cache revalidation directive and Age: https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.1.4 and https://www.rfc-editor.org/rfc/rfc9111.html#section-5.1
- Prior experiment: https://github.com/rmtaa0916/Freezer-Monitor/blob/coldwatch-hls-persistent-20261220/cloud/hls_screening.py

## What is different here

Use the existing authenticated, identity-pinned manual frame-check entry point and existing single START / cleanup STOP. The advisory and HA paths never read this flag. If unset or unknown, the manual endpoint keeps its existing behavior. Leave the optional pre-START STOP disabled during any separate experiment unless it is explicitly required and approved.

Only after separately authorized isolated testing, compare the existing baseline (unset) against `FREEZER_DIRECT_HLS_READINESS_EXPERIMENT=standard` and `revalidate`. The latter adds only the request header `Cache-Control: no-cache` to the readiness GET. The provider URL is not rewritten, cache-busted, shared or logged. Readiness follows no redirects and fetches only the opening manifest bytes. It samples up to five times at offsets 0/1/3/6/10 seconds from receipt of the stream URL, stopping at the first valid 200 or any non-404 response. A valid playlist immediately hands off to the same one-frame decoder once. The 12-second window limits *scheduling*; Python socket timeouts are not an absolute network deadline. The existing decoder retains its own timeout.

Do not start concurrent sessions or interrupt the current live worker. Only test on a separate authorized camera or a separately approved non-overlapping test window. Alternate arms across comparable independent starts and honor the existing cooldown. Report sample count, manifest-ready rate and time, first-JPEG rate and time, and cleanup success. Pair the bounded numeric Age value (or UNKNOWN) with the initial manifest HTTP status. Age missing/zero does not prove the response came from origin; a 200 manifest with a decoder error is a separate outcome, not a top-level failure. Compare end-to-end latency before declaring a speed or reliability win.

Offline test:
```sh
cd cloud
python3 -B -m unittest -v test_hls_startup_experiment
```
