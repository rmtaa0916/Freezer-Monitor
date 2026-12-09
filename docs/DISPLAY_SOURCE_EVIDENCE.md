# Recovered camera evidence: 9 December 2026

Three private camera JPEGs were recovered through the owner's Google Drive.
The 18:26 canonical adaptive reference and earlier seven-frame replay archive
were not recovered by the bounded local image/JSON inventory. The rolling
calibration file exposed only its current revision; its capture implementation
explicitly removes obsolete unpinned revisions. No recovery or accuracy claim is
made for absent historical images.

The older image visibly shows a minus sign and the digits 82. This is a camera
annotation, **not an independently measured physical temperature**. It is useful
for classifier diagnosis, not accuracy validation.

| Embedded camera time (PHT) | JPEG fingerprint | Near-white left/right | Pair-fit crop positions | Nominal pair fit |
| --- | --- | --- | --- | --- |
| 8 Dec 2026, 00:46:43 | `9ec4cfff669f8310` | 50.51% / 38.64% | 1 of 5 | Yes |
| 9 Dec 2026, 22:21:26 | `d36dcbbce64aaf66` | 67.68% / 68.18% | 0 of 5 | No |
| 9 Dec 2026, 22:26:26 | `c70eb38094b4f970` | 67.68% / 71.59% | 0 of 5 | No |

Near-white means grayscale intensity >=245. It is an observation, not a standalone
rejection threshold: the clear digit 8 itself contains many bright pixels. The
recent crops visibly merge bright areas and have poor digit-class margins.
These observations suggest lost digit-shape information; they do not establish
infrared illumination, exposure settings, refresh phase or physical temperature
as the cause. The frames are five minutes apart and cannot be used as one
acquisition's temporal consensus.

Render's input-stream metadata for the 22:16, 22:21 and 22:26 captures reports
640x360 before output JPEG scaling. The calibration decoder already preserves
native input detail up to 1920 pixels wide; enlarging an existing 640x360 frame
cannot recover information absent from the source. The camera's published MIOT
specification lists a 1920x1080 stream request option, but actual provider output
at that option has not been tested. No camera stream request was changed.

Specification checked directly:
https://miot-spec.org/miot-spec-v2/instance?type=urn:miot-spec-v2:device:camera:0000A01C:chuangmi-046a01:1

For this diagnostic comparison, manually inspected boxes were used: old left
`[381,41,390,52]`, right `[390,41,398,52]`; recent left `[366,127,375,138]`, right
`[375,127,383,138]`. No reference enrollment, homography acceptance or physical
movement measurement is implied. The original pair classifier and thresholds
were used unchanged.

`experiments/perspective/audit_observed_crops.py` now supports a hash-bound
private manifest with explicit digit boxes. It reports five-position fit and
brightness diagnostics while keeping `reading=null`, `validated=false`,
`alignment_verified=false` and `temperature_accuracy=null`. It never captures
camera frames or updates monitoring.

Next source-quality experiment should compare the current capture with a
controlled alternative while preserving exact JPEG hashes, native input
dimensions and camera times. Only after readable digit structure is available
should recognition tuning proceed. Any source setting change or experimental
live activation requires its own reviewed scope; nothing in this report changes
the camera, production worker, enrolled reference, alert threshold or delivery.
