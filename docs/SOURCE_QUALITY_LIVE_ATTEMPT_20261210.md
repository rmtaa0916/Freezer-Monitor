# Source-quality live attempt — 10 December 2026

The approved comparison did not produce a usable JPEG. No HD comparison or
temperature accuracy conclusion can be drawn from this attempt.

## Evidence

- Baseline/main: `99f783ba94211c1fc21f4f47747bfa1466e3cc5e`.
- Reviewed diagnostic worker: `ededafe92f58d4a9a4241f3b6f3d57a9506d57bd`.
- Client: `383bc9fa48312bcd8ad3e41f9083b982f8425e02`.
- Diagnostic deployment: `dep-dcd0l1favr4c73a5eqig`, live at 02:13:42 UTC.
- Capture window: 02:14:51–02:16:51 UTC (10:14:51–10:16:51 PHT).
- Apps Script manually dispatched profile 2 at 02:15:20 UTC.
- Request ID: `1796868920732-1c0fc34a-60cd-4a1a-ad25-9a21a72b9a42`.
- Render receipt start: 02:15:21.161955729 UTC.
- Render decoder diagnostic: `UPSTREAM_NOT_FOUND`, 02:15:22.632770484 UTC.
- Render receipt completed: 02:15:22.632802045 UTC.
- Read-only receipt lookup at 02:17:12 UTC confirmed `FRAME_DECODE_FAILED`,
  matching request/revision and no image. It did not initiate another capture.
- The client stopped before image publication and before profile 1 dispatch.
  Its one-shot journal remains to prevent repeating the request accidentally.

The client initially surfaced the known failure response as
`SOURCE_CANARY_RESPONSE_INVALID`, since its image validator expected a success
payload. The experimental client now recognizes bound, fixed-label capture
failures before image validation. It logs only an allowlisted decoder reason,
still stops immediately, and does not retry or advance to the second profile.

## Restoration

Rollback `dep-dcd0ne142hec738lcp6g` restored baseline `99f783b`, live at
02:17:47 UTC. The three `FREEZER_SOURCE_CANARY_*` service settings were removed
and saved without another deployment. Connector reads confirmed baseline live
and all three keys absent. No alert thresholds, recipients, recognition
acceptance rules, rolling calibration image, main branch or web app deployment
were changed.

The temporary Apps Script helper was replaced with closed functions that only
throw `SOURCE_CANARY_F06_CLOSED`; its one-shot journal was retained. Saving was
verified and a manual receipt-function call at 02:20:50 UTC returned that closed
guard immediately, without a network or camera call. The improved client source
is retained only on the experimental GitHub branch. Its ten offline checks pass.

The earlier 9 December deployment was interrupted before capture and remained
deployed after its two-minute window expired. On resumption it was rolled back
first (`dep-dcd0hrutlv9c73cq1vd0`, live 02:05:55 UTC), and its saved canary
settings were cleared. Editor execution history showed only its preflight,
not a source-quality acquisition.

## Remaining validation

The stream's upstream 404 prevented comparison. This is not evidence that
profile 1 improves or worsens the source, or that the classifier is correct.
Do not reuse the old request ID or clear its journal to force another capture.
Any later attempt needs fresh request identities and a bounded window, with
baseline restoration completed in the same active session. Independently
confirmed physical temperature labels remain necessary for alert activation.
