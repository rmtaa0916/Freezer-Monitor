# Coldwatch: one stream owner, read-only frame requests

Status: architecture proposal; no runtime, scheduler, alerting, or deployment change.

## Decision
Separate acquiring Xiaomi video from sampling it. Run one camera-specific stream owner inside the current single Render instance. It keeps one authorized HLS session and one decoder, publishing only the latest eligible frame into a bounded, in-memory slot. Scheduled and manual samplers read that slot through an authenticated, read-only path. A sampler must never call START, STOP, refresh a stream URL, or fall back to the old capture path when the slot is empty.

```text
Xiaomi HLS ──> Render owner + decoder ──> latest-frame slot
                                              │
                     five-minute check ────────┴──> existing alignment / digits
```

## Why
The current integrated check is coupled to camera acquisition. The experimental frame-check path also serves both as an admission point and as a sampler depending on its timing. In one staging run a successful HLS session delivered advancing video for about two minutes, while other starts failed before their first frame. That supports stream ownership and reuse as a hypothesis, not a Xiaomi 404 fix or proof of five-minute continuity. The 4:30 fallback used by another integration is a measurement point, not an enforced expiry on this camera.

## Render boundaries
- **Control:** a separate internal job or authenticated owner-only control starts one bounded staging run. The existing capture lock stays authoritative: the legacy path and staged owner must never open a camera session concurrently. Adding replicas does not solve acquisition. For the pilot, do not start across a redeploy, during a scheduled-capture window, or if an old owner’s cleanup is uncertain.
- **Read:** a separate authenticated endpoint returns frame status and freshness immediately. A live-frame result is passed internally through the existing clock, alignment and digit checks. The read path has no camera client, start capability, or restart fallback. Distinguish NOT_READY, STALE, and LIVE. Keep existing monitoring and alert decisions out of the pilot.
- **State:** IDLE → STARTING → LIVE → STOPPING → IDLE or BACKOFF. If transport fails before the first frame, stop and record the classified failure. Back off and retry only within a fixed budget after a confirmed stop. Uncertain stop latches the owner out; no blind retry or emergency second stream. Clear the in-memory slot on an owner change, loss of freshness, and teardown.
- **Freshness:** require an advancing frame sequence and media timestamp, bounded age using monotonic time, and a valid source clock before any temperature can be accepted. Start with the existing staging age guard, not a new calibration. A frame is private and volatile. Do not put image bytes, signed URLs, raw credentials, or raw decoder output in logs. Log only phase, result code, times and counters.
- **Expiry:** honor provider-declared expiry and the existing expiry guard. If absent, use a finite test deadline; don't assume 4:30 is the provider's expiry. If the process restarts or Render sleeps, fail closed until ownership and any earlier cleanup are safe. Do not add a billing upgrade, external restreamer, or keepalive workaround to this pilot.

## How this maps to the code
Keep `cloud/persistent_hls.py` and `cloud/secure_hls_origin.py` as the decoder and transport foundation. Use `cloud/hls_reuse_trial.py` as staging evidence, not the production interface. Refactor its combined admission/sample behavior into an owner plus a pure reader, and route the reader separately in `cloud/health_server.py`. Leave the current integrated check and Apps Script scheduler unchanged until a separately reviewed cutover.

## Verification and decision gates
1. **Synthetic tests:** many simultaneous read requests never trigger START; repeated requests do not return an old frame as fresh; settled PTS advances along with real time; pre-frame 404, mid-stream loss, expiry and restart fail safely; cleanup failure blocks another owner; existing routes behave as before.
2. **First live gate:** isolated staging run, 1 START, fresh advancing frames around 4:30 and 5:00, and confirmed STOP. A failed start does not measure lifetime. The scheduled five-minute test remains separate from this architecture proposal.
3. **Second live gate:** on a later isolated staging run only, sample across multiple five-minute boundaries and compare against the current open-capture-close flow in matched windows. Report starts per fresh scheduled result, first-frame success, missed slots, longest interval without a fresh frame, and any false fresh returns. Count admitted runs separately from transport misses.
4. **Decision:** continue only if it lowers starts per fresh scheduled result without longer blind intervals or any overlapping ownership. If coverage does not improve, retain the existing path; distinguish the remaining vendor startup problem from automatic alignment/recognition.

References: [Frigate single-stream restream](https://docs.frigate.video/configuration/restream/#with-single-stream) · [go2rtc snapshots](https://github.com/AlexxIT/go2rtc/blob/master/pkg/README.md#snapshots)
