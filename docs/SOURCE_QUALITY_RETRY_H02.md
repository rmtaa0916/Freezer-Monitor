# H02 candidate: same-URL decoder retry and two-profile comparison

Development only. No camera call, Apps Script deployment or Render deployment
was made while implementing this candidate.

## Verified starting state, 10 December 2026

- main: `99f783ba94211c1fc21f4f47747bfa1466e3cc5e`.
- experimental starting HEAD: `b1a774dfb357bfea2610ae1775b8cf1ec7aaf71f`.
- Render service `srv-dcbcvkp7lnhs73ecbn80`, workspace
  `tea-dc0jmil9el5s73ebk8k0`: auto-deploy off, branch main.
- Latest live deployment: `dep-dcd0ne142hec738lcp6g`, baseline `99f783b`.
- Bridge read-only inspection receipt `cw_404_inspect_20261210_h01` completed
  with exit 0. Its inventory output was truncated; no complete local-revision
  reconciliation is claimed from the truncated inventory.

## Diagnosis and bounded correction

The recorded failure is a decoder-classified upstream 404 after the profile-2
stream action. No JPEG exists from that request. The available diagnostic does
not identify whether the missing resource was the playlist or a media segment.
It cannot establish invalid profile selection, provider propagation delay,
expired URLs, or permanent source unavailability.

Code comparison: baseline `capture_with_404_retry` allows three captures, with
3/7-second waits and a 20-second retry-admission budget; each capture obtains a
new provider URL. The source-quality route instead made one capture/decode.

H02 keeps one stream-start action per logical request and retries only the
same returned URL once after a confirmed `UPSTREAM_NOT_FOUND`, waiting three
seconds. This tests the propagation-delay hypothesis without repeating a cloud
action. A persistent 404 still fails closed. It does not reproduce baseline's
URL-renewal strategy, nor prove that this strategy will resolve the live error.

Both decodes remain under the existing shared capture lock. Device verification,
credential handling and HTTP receipt caching are unchanged. Each decode admission
checks the active window; a retry is denied if elapsed time plus the pause reaches
20 seconds, or if the window closes. The 20 seconds is an admission budget, not
an end-to-end timeout: an admitted decode retains the existing 30-second timeout.
Rate limits, access failures, timeouts, connection errors, malformed JPEGs and
uncertain cloud-action failures never retry. Only allowlisted labels/counts are
returned; signed URLs and decoder stderr are never exposed.

## Concrete activation procedure — separate approval required

1. Review the exact final experimental commit and test report. Recheck main,
   live deployment, auto-deploy off and saved baseline rollback source. Read
   canary key names only; protect all secret values. Do not assume prior approval.
2. After explicit authorization for a temporary Render diagnostic deployment,
   establish an explicit future UTC window of at most 120 seconds. Verify health
   before opening that window. Any client installation/execution is separately
   subject to the user's restriction against Apps Script deployment; the H02
   source is prepared here only, not installed or deployed.
3. Use `freezer_source_canary_h02.gs` only through a subsequently approved client
   execution path. Its separate `FREEZER_SOURCE_CANARY_H02_JOURNAL` generates two
   fresh timestamp-UUID request IDs at execution. Do not pre-generate stale IDs,
   clear F06's journal, reuse F06 identities, or reopen its closed helper.
4. Dispatch profile 2, then profile 1 only after successful validation and private
   preservation of the first JPEG. Maximum: two logical acquisition requests,
   two stream-start actions, four decoder invocations and two private JPEGs.
   Server receipts remain process-local; this is a client/operator budget, not
   a durable server-wide two-request quota. No extra client or direct requests.
5. On any failure, stop the comparison. A network ambiguity or receipt loss
   permits read-only receipt lookup only, never another acquisition. Lookup
   never starts the pending second profile. An uncertain file publication also
   stops; do not create a duplicate file to obtain a clean receipt.
6. Preserve exact JPEG bytes privately with SHA-256, profile, request ID, actual
   dimensions and embedded camera time. Compare unscaled originals and matched
   digit crops for merged bright strokes, clipping and shape. Requested profile
   is not native-HD evidence. Keep readings null and validation false.
7. In the same active session, restore the verified baseline deployment and
   original configuration; remove the three temporary canary keys, verify their
   absence and baseline health/revision, then close the temporary execution path
   while retaining its journal. Do not leave the diagnostic deployment active
   merely because the capture window expired. If rollback cannot be verified,
   report the unresolved state immediately; do not declare restoration.

No capture times are scheduled and no deployment is authorized by this document.
Usable images and independently confirmed physical temperature labels remain
blocking requirements for classifier-accuracy or temperature-alert claims.

## Offline validation

- Full cloud regression: 270 tests passed (6.252 seconds).
- Targeted source-quality subset: 22 tests passed.
- New H02 client: 11 offline safety checks passed; original F06: 10 passed.
- `git diff --check`: passed.
- Read-only live `/health`: STAGING_READY, monitoring_enabled=false,
  fresh_frame_verified=false. This is service health, not capture/alert readiness.

No new original images or physical labels were acquired. No native-HD,
recognition-accuracy or alert-readiness improvement is claimed.
