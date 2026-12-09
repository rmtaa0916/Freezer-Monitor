# Bounded source-quality comparison — experimental, not activated

The recovered images show a clear older display and two recent ambiguous,
merged-bright digit crops. Render reports native 640x360 input. To test whether a
different *requested source resolution* provides more useful evidence, this
candidate adds a separate authenticated diagnostic route. It does not change the
normal sampler, calibration file, recognition thresholds or alert inputs.

The exact camera's primary MIOT specification advertises service 7/action 1 with
video-attribute 1 = 1920x1080 and 2 = 1280x720. The existing application requests
2, but observed provider input is 640x360. Specification support is not evidence
that the live provider will honor a 1080p request. Do not upscale 640x360 evidence
and call it native HD.

## Implemented safeguards

- `/v1/camera/source-quality` requires both calibration and source-canary flags,
  the existing bearer token and vault, and a valid UTC window of at most 120 s.
- Exact request keys: `revision`, `envelope`, `expected_device_id`,
  `video_attribute` (integer 1 or 2), and `intent=compare-source-quality`.
- The original device model/name/online checks and shared `CAPTURE_LOCK` apply.
  A capture session permits one exact selected stream-start action. Normal
  callers still select 2; no night-vision, WDR or persistent setting is written.
- `X-Freezer-Request-Id` is mandatory and uses the existing timestamp-UUID
  format. A separate process-local receipt cache binds IDs to request bodies and
  verified JPEGs. Same-ID duplicates return the cached result; changed bodies
  conflict. Restart/cache loss is not durable exactly-once delivery.
- `/v1/camera/source-quality-receipt` is read-only and stays available after the
  capture window while its flags remain enabled. A missing receipt must not
  trigger an automatic capture retry.
- Success reports actual JPEG dimensions, full SHA-256, requested profile and
  private `image_b64`. It always reports `reading=null`, `validated=false`,
  `monitoring_enabled=false`, `fresh_frame_verified=false`. It does not infer a
  temperature, enroll a reference, create a permanent image or call alert code.
- Normal integrated receipts retain their original snapshot contract. Source
  images cannot be injected into the integrated cache.

## Activation is a separate approval step

This branch is not deployed. To perform the experiment on the existing service,
the operator must explicitly authorize a temporary diagnostic deployment and
its rollback. Before activation, verify the precise candidate, service baseline,
current configuration and rollback source; do not change threshold or recipient
configuration.

Enable `FREEZER_SOURCE_CANARY_ENABLED=1` and set
`FREEZER_SOURCE_CANARY_START_UTC` / `FREEZER_SOURCE_CANARY_END_UTC` to explicit
10-digit epoch-second values no more than 120 seconds apart. Existing
`FREEZER_CALIBRATION_ENABLED=1` is also required. The operator sends two manual
requests, one for each profile, using separate fresh IDs and existing authorized
encrypted camera credentials. The code imposes no global two-request budget;
the two requests are the operator's experimental scope. Never log credentials,
provider URLs, response image data or signed download links.

Preserve the exact returned JPEGs privately, compare native dimensions, digit
shape, clipping, fit/margins and camera clocks, then let the window expire and
restore the prior flags/configuration and service revision as approved. Do not
reuse these captures as physical temperature labels. If both profiles remain
640x360 or merged-bright, report that finding rather than infer improvement.
No automatic HD adoption or temperature-alert activation follows this test.

Primary specification checked:
https://miot-spec.org/miot-spec-v2/instance?type=urn:miot-spec-v2:device:camera:0000A01C:chuangmi-046a01:1
