# Passive link diagnostics
This experiment is based on the controlled cold-policy worker. It does not change
START/STOP, cooldown, GET counts, the 240-second lease cap, or OCR. Opt-in
capture tracing now associates the allowlisted Singapore relay node with each
existing HLS attempt and reuse, and records the HTTP Age header only when it is
an integer in range. No full URL, query string, tokens, headers, or media are
persisted. The helper currently exposes only the URL to the worker, so vendor
expiry and readiness are explicitly marked not_exposed, not inferred from START.

For each observed cold START, compare relay, link issue duration, first playlist
GET age/status, response Age if present, and eventual capture/upload result.
Use distinct STARTs as the denominator, not repeated GETs or warm reuses. Keep
warm reuse successes and link-age survival separate. A missing Age header is
not evidence of an origin response. A relay association is not proof of cause.

If the existing helper's normal action response exposes expiry/readiness in a
later instrumented version, use a request-bound safe scalar metadata contract
and validate it before logging; never persist raw responses or issue an extra
camera call solely for diagnostics. Evaluate candidate policies separately,
using fresh-frame coverage and STOP confirmation; do not treat camera advisories
as independently validated alarm readings.
