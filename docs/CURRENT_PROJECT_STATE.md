# Coldwatch — canonical shared project state

Last reconciled: 2026-12-13 21:14 PHT (13:14 UTC). Maintainers: user-directed ChatGPT / Codex agents.
This is the shared handoff record, not a production configuration, authorization token, deployment request, or assertion that monitoring works.

## Current priority and gate

Restore the original Xiaomi HLS acquisition before changing display recognition. Production remains unverified as a monitoring system. Keep independent freezer monitoring in place.

**Current gate: STOP before any further live camera/API diagnostic.** The user separately authorized one `freezerCloudCheckFrame` invocation, which Codex reports was executed exactly once. Its result is not available. Current scope is read-only retrieval of that existing invocation's execution evidence; do not replay it.

## Independently checked repository and deployment state

| Component | Revision / state |
|---|---|
| Main | `99f783ba94211c1fc21f4f47747bfa1466e3cc5e` |
| Render staging service | `srv-dcbcvkp7lnhs73ecbn80`; same main commit live; deployment `dep-dcf1cuc0916s739ibqsg`; auto-deploy and previews off; not the separate Apps Script dashboard |
| PR #3 | Open draft, not merged; `coldwatch-seven-file-recovery-20261213` @ `ffe941ca2c31f9cbef5d87f08295d6002842b854` |
| PR #4 | Open draft, not merged; `coldwatch-alexa-evidence-correction-20261213` @ `ec3e05d6b5051322850a54fe070465ef9d5170f7` |
| Crop experiment | `coldwatch-perspective-crop-fallback-20261213` @ `ecb897b031e2c1f456a0db2f3b01da1e346a99b6`; parked; no PR or deployment |
| Live webapp | Direct HTTP response not verified; Render deployment status is not proof of reachability or working monitoring |

Sources: [main](https://github.com/rmtaa0916/Freezer-Monitor/commit/99f783ba94211c1fc21f4f47747bfa1466e3cc5e), [PR #3](https://github.com/rmtaa0916/Freezer-Monitor/pull/3), [PR #4](https://github.com/rmtaa0916/Freezer-Monitor/pull/4), [crop candidate](https://github.com/rmtaa0916/Freezer-Monitor/commit/ecb897b031e2c1f456a0db2f3b01da1e346a99b6), [Render service/logs](https://dashboard.render.com/web/srv-dcbcvkp7lnhs73ecbn80).

## Additional Codex reconciliation (read-only, 2026-12-13 20:29 PHT)

- The user-provided Apps Script project was pulled successfully with local `clasp` 3.4.1 into a temporary directory. No remote files or deployments were changed; no source contents or ID were printed or stored here.
- The pulled project contained 26 files (24 `.js`, one `.html`, one `.json`). The existing `FREEZER_ALEXA_PROBE_R83_JOURNAL` marker was present. The exact newer marker `FREEZER_ALEXA_PROBE_CALLER_ENABLED` and function name `freezerAlexaSourceProbe` were absent. This confirms source access, not that a particular release is the active monitoring deployment.
- `clasp deployments` returned four deployment entries referencing versions 43 and 44. Their active mapping was not correlated with the Render service or the separate dashboard deployment.
- A read-only GET to `https://freezer-monitor-staging.onrender.com/health` timed out after 10 seconds with no HTTP response. This is the Render staging backend; the actual Apps Script dashboard URL/revision remains unverified.

## Codex one-shot frame-check handoff (received 2026-12-13 21:14 PHT)

Codex reports that it re-read this canonical state, inspected current main and the pulled live Apps Script source, and statically traced the reachable `freezerCloudCheckFrame` call graph. It found vault reads and one UrlFetch to the fixed `/v1/camera/frame-check` endpoint, with no reachable trigger, email, Sheets, Drive or property writes. These are Codex-reported observations, not independently reproduced in Chat mode.

Following separate explicit user authorization, Codex invoked the function exactly once with `clasp run`. Exit code 0 was observed, but the function is void and no result was exposed. `clasp logs` could not run because the GCP project ID is unset. Codex's Render log query returned no entries. Exact invocation timestamp/execution ID was not supplied. No conclusion about actual HLS, JPEG, freshness or recognition status follows from the command exit code.

ChatGPT read the latest coordination file and discovered available connector capabilities and searched the plugin directory for Apps Script execution history / Google Cloud Logging. No compatible execution-history/log-reading action was available. The existing invocation result therefore could not be retrieved from this chat. No further camera request or configuration change was made. A connector capability limitation does not establish that the execution record is absent.

**Next step: read the existing `freezerCloudCheckFrame` execution in the correct Apps Script project's Executions view (or already-authorized read-only logging access), correlate the exact invocation time/ID, and record only its sanitized status/error. If no result is retained, report that uncertainty and stop. Do not set a GCP project, change logging configuration, or rerun the function under current scope.**

Handoff identifier: CODEX_HANDOFF_END_20261213

## Existing acquisition evidence (PHT, UTC+8)

- Dec 12 23:18, 23:22 and 23:33: original fixed-sampling HLS acquired 640x360 frames. At 23:33, three frames were clock-age candidates, none qualified because alignment failed.
- Dec 12 23:25: three attempts failed with UPSTREAM_NOT_FOUND.
- Dec 12 23:52:25: latest successful JPEG observed in reviewed logs (17,866 bytes); alignment failed.
- Dec 13 08:37: three attempts failed with UPSTREAM_NOT_FOUND.
- Dec 13 09:47: HLS stop/start confirmed; subsequent decoding still returned UPSTREAM_NOT_FOUND.
- Dec 13 10:42: upstream connection failure.
- Dec 13 11:07:47: latest recorded UPSTREAM_NOT_FOUND in reviewed logs; no later acquisition success observed. Absence of logs does not prove current failure or scheduler status.
- Main baseline restored at Dec 13 11:53:48. Render history shows a manual candidate deployment of `c1de0479a72304012ae64dc5709f10317c2c669a` at 11:49 PHT, then an API deployment restored `99f783ba` at 11:53 PHT; this did not establish acquisition recovery.
- A read-only query for app logs from Dec 13 19:14–20:14 PHT returned no entries; absence of logs does not establish scheduler or camera state. A read-only GET to the Render `/health` endpoint timed out after 10 seconds. Direct health remains unverified.

Source contract: `cloud/live_frame_check.py` and `cloud/calibration_capture.py` on main. Xiaomi Singapore region, identity-pinned stream action (7,1,[2]), validated HTTPS HLS address, fixed sampling, existing bounded 404 retry. The sanitized decoder label cannot distinguish playlist vs media-segment 404. Do not infer an auth defect, camera movement, or persistent provider outage from that label alone.

## Recognition work (separate, parked)

- Main V1 digit boxes (half-open x,y,x2,y2): left (381,41,390,52), right (390,41,398,52). Existing ordinary similarity alignment uses sparse V1 anchors; +/-32 px, +/-3 degrees, scale 0.94–1.06; score >=0.83, min anchor >=0.72, margin >=0.035.
- Diagnostic perspective prototype under `experiments/perspective/` uses V2 coordinates and full reference images. V2 boxes (366,127,375,138), (375,127,383,138). Do not pass V2 rectified coordinates directly into V1 recognition.
- Crop branch is sparse-reference translation only, not full projective localization. Prior chat reported one shifted-panel smoke test and seven unchanged crop-consensus tests passing; treat as reported local results, not independent CI or live evidence. Exact commit file hashes were checked in prior handoff. No broad regression or live validation demonstrated. Do not deploy on synthetic results.
- Preserve existing acquisition, digit confidence, freshness, missing-data and abstention rules; never infer sign/units or interpolate.

## Earlier handoffs — reported, not independently reproduced here

- Xiaomi session reauthorization completed; later HLS attempts still failed.
- Earlier reusable HLS adapter attempts did not establish JPEG acquisition.
- PR #3 reported 17 passing isolated normalization/geometry tests.
- R90/Alexa evidence is not accepted as HLS recovery proof. Alternate source investigation is out of scope.
- If Codex has newer results or local-only changes, record exact evidence, revision, command/result and timestamp here before treating them as verified. Do not repeat old investigations just to synchronize.

## Current scope and next action

Allowed now: read-only source/history/log review and maintaining this handoff on the dedicated coordination branch. Keep PRs #3/#4 and crop branch untouched. No camera request, private image/credential access, Alexa, auth or schedule changes, merge, deployment, or broad tests.

Next gate: recover the already-executed function's existing Apps Script execution history/logs. If unavailable, stop with unknown outcome. No repeat live diagnostic or live change without a new explicit user instruction. Do not retain private image data or signed URLs in Git.

## Agent synchronization protocol

1. Start each session by reading this file from branch `coldwatch-project-state` (not from main), then compare actual GitHub/Render state and latest explicit user scope. Never assume the branch's base represents the current deployment.
2. State discrepancies, especially uncommitted Codex changes, stale handoffs or unverified test claims. Latest user instruction controls; this file does not grant permission.
3. Execute only the bounded authorized step. Prefer small reversible changes in isolated branches; verify exact revision and actual results.
4. Before handoff, update this file on the coordination branch only, using current blob SHA and checking for concurrent edits. Record local-only work separately from pushed commits; do not overwrite another agent's evidence. Do not include credentials, device identifiers, signed URLs or private images.
5. Each handoff should include timestamp/timezone, agent, scope, branch/commit, deployment status, actual checks/results, blockers, actions not taken and next gate. Distinguish verified evidence from reported history.

## Handoff log

- 2026-12-13 PHT — ChatGPT: reconciled main, Render live revision, PRs #3/#4 and parked crop branch; reviewed HLS history; recorded live diagnostic gate. Created coordination-only record with user approval. No changes to production or experimental branches.
- 2026-12-13 20:29 PHT — Codex: read this state, reconciled GitHub/Render and the user-provided Apps Script project through read-only `clasp pull`; recorded source markers, deployment-version limits and Render health timeout. Main, PRs and crop branch unchanged; no live diagnostic, source write or deployment.
- 2026-12-13 21:14 PHT — ChatGPT: accepted Codex one-shot handoff; verified latest shared file contents, checked execution-history connector availability and plugin discovery, found no compatible access. Recorded unknown HLS outcome and read-only evidence retrieval gate. No camera replay, source changes, trigger/schedule changes, merge or deployment.
