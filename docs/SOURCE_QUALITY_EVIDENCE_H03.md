# H03 diagnostic evidence — offline candidate only

Parent: 4912807dbf0abfd47fb118b163b6cace408bbfb3. H03 adds bounded, per-decoder-attempt evidence to the default-off source-quality endpoint. The existing H02 same-URL retry, capture lock, device pinning, window checks, receipt handling, thresholds, worker and F06/H02 clients are unchanged.

Only the source-quality decoder requests FFmpeg level+info; the production decoder is untouched. Strip URL text and separate error-level prose from info metadata before existing error classification. Mixed 404 and other explicit failure signals fail closed. Unknown or oversized stderr yields no stage evidence. Input dimensions refer to the mapped input stream, not native camera sensor capability or JPEG output. No extra HTTP probes or cloud actions.

Offline prototype: 20 synthetic tests passed, plus local FFmpeg generated-media test (1280x720 input versus 640x360 JPEG). Exact commit tests and full dependency-matched regression are still required. The local ARM64 Debian environment lacks three pinned packages and has NumPy 2.2.4; resolver timed out. No live capture, camera setting change, Apps Script installation or Render deployment. No usable new camera frame or independently confirmed temperature label. Do not advance the experimental ref until acceptance gates pass; no production promotion.
