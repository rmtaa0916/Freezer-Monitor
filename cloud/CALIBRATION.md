# Manual display calibration

Enable only for the owner's manual sample with FREEZER_CALIBRATION_ENABLED=1. The authenticated POST route uses the same encrypted session, pinned camera ID, shared capture lock, provider URL validation and bounded decoder as the proven metadata-only frame check. No public image URL, public file, server-side image persistence, automatic image capture, temperature record or alert is created. It returns one JPEG privately over HTTPS to the Apps Script caller.

Install freezer_cloud_calibration.gs beside the working session-store script. Run freezerCaptureCalibrationSample. Approve Drive permission if prompted and appropriate. It verifies JPEG boundaries, byte count and fingerprint, creates a private file in My Drive, checks sharing access and refuses to return a link if sharing is not private. View the resulting file privately. Delete the calibration file after use according to applicable lab privacy rules. Disable the calibration flag after acquiring the needed sample.

Identify the two digit bounding boxes in the original frame. Share only the freezer display crop with the developer if appropriate; do not share credentials or unrelated camera contents. Determine display segment color, contrast, font and perspective from the sample before tuning the recognizer. JPEG decoding is established but frame age is not; freshness and true readings must be validated separately. This is not yet a validated alarm system.

## Reflected display (shadow diagnostic)

On an already captured, clock-qualified 640×360 color frame, when normal
recognition has no advisory candidate, the reflection shadow scans the
full image for red digit components and a nearby minus sign. It does not need
manually enrolled boxes or fixed coordinates. Its candidate is marked
unvalidated and is logged only as a status; it does not change frame selection,
return a temperature to Apps Script, update Sheets, or send alerts. It never
requests another camera capture.
