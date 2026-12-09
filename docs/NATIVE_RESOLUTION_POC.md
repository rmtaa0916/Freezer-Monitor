# Native-resolution offline prototype

Experimental, not called by the production capture pipeline. Supports exact 640x360, 1280x720 and 1920x1080 JPEG dimensions. Higher-resolution recognition is shadow-only. Canonical area averaging preserves existing calibration geometry but does not exploit native detail; separate native-scale digit fitting and real labeled camera evidence are needed. No change to camera stream parameters, credentials, alerts, triggers or live deployments. Reject unsupported dimensions and malformed images.
