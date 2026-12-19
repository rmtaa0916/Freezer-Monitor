# Manual display calibration

Enable only for the owner's manual sample with FREEZER_CALIBRATION_ENABLED=1. The authenticated POST route uses the same encrypted session, pinned camera ID, shared capture lock, provider URL validation and bounded decoder as the proven metadata-only frame check. No public image URL, public file, server-side image persistence, automatic image capture, temperature record or alert is created. It returns one JPEG privately over HTTPS to the Apps Script caller.

Install freezer_cloud_calibration.gs beside the working session-store script. Run freezerCaptureCalibrationSample. Approve Drive permission if prompted and appropriate. It verifies JPEG boundaries, byte count and fingerprint, creates a private file in My Drive, checks sharing access and refuses to return a link if sharing is not private. View the resulting file privately. Delete the calibration file after use according to applicable lab privacy rules. Disable the calibration flag after acquiring the needed sample.

Identify the two digit bounding boxes in the original frame. Share only the freezer display crop with the developer if appropriate; do not share credentials or unrelated camera contents. Determine display segment color, contrast, font and perspective from the sample before tuning the recognizer. JPEG decoding is established but frame age is not; freshness and true readings must be validated separately. This is not yet a validated alarm system.

## Reflected display (optional diagnostics)

When a reflected display is clearer than the panel itself, privately enroll three
non-overlapping normalized boxes on an original color **640×360 Render capture**:
the reflected units digit, the reflected tens digit, and the visible reflected
minus sign, in left-to-right camera order. Set `FREEZER_REFLECTION_SHADOW_ROIS`
to a compact JSON list of three `[x0,y0,x1,y1]` boxes. Do not derive production
coordinates from a cropped, letterboxed, or zoomed phone screenshot alone.

This opt-in check operates only on an already captured, clock-qualified frame
when the normal recognition has not produced an advisory. It never requests
another capture, changes frame selection, returns a temperature to Apps Script,
updates Sheets, or sends alerts. Render logs only the classification status,
not the temperature or frame. Validate against the independent thermometer
across distinct captures (including negative controls) before considering any
production use. Color loss, missing sign, bright blobs, and ambiguous digits
are rejected; the capture/stream pathway is unchanged.
