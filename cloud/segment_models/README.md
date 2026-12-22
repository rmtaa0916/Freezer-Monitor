# Staging digit reader

Unmodified ONNX assets from Tinnci/anshin (Apache-2.0).
Source https://github.com/Tinnci/anshin/tree/2d910ee325eb2a0c2beb675dfcae7fc47ce6ac04/app/src/main/assets
Renamed crnn_seven_seg.onnx and svtr_seven_seg.onnx to crnn.onnx and svtr.onnx.
See LICENSE and the hashes in segment_reader.py.

Only freezer-monitor-staging runs this observer. Set FREEZER_ONNX_SHADOW=0 to disable.
The existing authenticated frame route supplies input. The 85x65 grayscale Coldwatch bezel template (display blanked, no full frame) is checked
by SHA-256. A busy observer skips new work. Logs contain CRNN gray/color and SVTR
gray/color votes in order. A candidate requires a matching pair across models and
no conflicting readable vote. Frame age checks do not establish camera-clock freshness.
Candidates are unvalidated digit pairs with no sign, unit, dashboard or alarm effect.
Rollback by deploying 0cbbf10c02b814c5c6bfd9cccc75ff6942110d60 to the same staging service.

Reflected fallback uses the lower-left two-digit and trailing dash pattern
only if the direct path has no consensus. It flips the digit pair horizontally
and uses normalized grayscale and red intensity. Conflicting direct votes
block a reflected candidate. The dash is a locator, not a verified sign.
