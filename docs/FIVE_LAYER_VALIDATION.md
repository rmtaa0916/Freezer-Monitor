# Five-layer integration candidate
- Acquisition: report the selected input stream dimensions and decoder elapsed time from the same existing capture. No additional provider action; raw FFmpeg output is never logged.
- Calibration: existing private profile is experimental; keep reference values and images out of Git. The source timestamp is parsed before virtual reframing.
- Recognition: combine the existing native-size recognizer with the private profile in offline replay. Native-sized synthetic test inputs prove coordinate handling, not real-image accuracy. Do not treat upscaled 360p as a higher-resolution acquisition.
- Reliability: preserve the existing camera identity pin, action allowlist, lock, bounded retries and 30-second decoder timeout. Measure selected-input dimensions and elapsed time first. No extra routine request or retry.
- Integration: isolated branch, offline candidate, all recognition results are shadow-only. Production reference, alert path and Apps Script are unchanged. Actual 1080p acquisition needs separately reviewed authorization and a bounded one-shot live experiment; do not bypass the mode-2 action restriction.
