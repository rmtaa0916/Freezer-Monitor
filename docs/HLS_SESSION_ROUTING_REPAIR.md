# Diagnostic HLS session repair

The 11 December live H07 request passed camera identity and online checks, but
both bounded decoder attempts received `PLAYLIST_404`. Native Mi Home video
was working. No JPEG comparison or temperature conclusion resulted.

The current diagnostic starts HLS without first ending an earlier cloud HLS
session. A stale cloud session is a hypothesis, not a verified cause. This
candidate adds an isolated stop-then-start experiment to test it. It does not
rewrite the returned URL, change region, relax the HTTPS host allowlist, change
the normal capture implementation, or enable temperature recognition.

The exact camera specification advertises service 7 action 2 (`stop-stream`, no
inputs) followed by action 1 (`start-hls-stream`, selected video attribute).
The primary reference integration also stops a cloud stream before starting it:

- https://miot-spec.org/miot-spec-v2/instance?type=urn:miot-spec-v2:device:camera:0000A01C:chuangmi-046a01:1
- https://github.com/al-one/hass-xiaomi-miot/blob/master/custom_components/xiaomi_miot/camera.py (`async_get_stream_address`)

## Controlled activation

The existing authenticated source-quality route and its 120-second window must
be enabled, with the additional server-only flag
`FREEZER_SOURCE_CANARY_RESET_HLS=1`. Requests cannot enable reset in their body.
Without that exact flag, the original capture path is selected.

The shared capture lock, encrypted session validation, expected device ID,
model/name pin and online check all precede reset. The session allows one exact
stop only, verifies its success, then allows one start for the selected profile.
Neither operation retries on authentication failure. Uncertain stop delivery
cannot trigger another stop or a start. A reset can briefly interrupt another
viewer of the same cloud HLS stream; no camera reboot or persistent setting is
part of this experiment.

Before a live attempt, verify the candidate and baseline, use a fresh client
journal, retain earlier journals, and restore the baseline artifact and all four
temporary flags in the same active session. A successful comparison requires
two original JPEGs with validated hashes and native dimensions. Offline tests
alone do not establish that this fixes the provider's 404 response.

Regression checks cover the actual pinned SDK's action contract, action order,
device/online failures, malformed stop results, URL preservation, repeated and
uncertain actions, server-only selection, window expiry and shared-lock denial.

Local validation: 319 cloud tests passed under the pinned requirements; diff
whitespace checks passed. Live stop/start validation has not been performed.
