# Layer 3: asset runtime and semantic scene foundation

This experimental layer adds a reusable bounded asset downloader (immutable descriptors, HTTPS, no credentials, no redirect, exact length and format validation, optional SHA-256, deduplication, bounded cache, explicit fallback), and a semantic scene contract for equipment, camera observation, room, and six functional workspaces.

Asset descriptors are supplied by a reviewed build; do not trust an arbitrary remote manifest. The host and immutable revision are set by the caller. Synthetic fixtures are not operational data. Actual display digits remain separate from unknown door, compressor, power and internal temperature states.

Run `node --test webapp/coldwatch/assets/poc/runtime/*.test.mjs`. The module is not connected to the production application. Meshopt and GPU texture transcoding are independent acceptance gates. A semantic scene contract is a design foundation, not a completed model or visual redesign.

## Verified acceptance evidence — 2026-12-08

Source revision: `1285f103bc7ea94c6989b39085a1ffa26b07960f`. Bridge receipt: `coldwatch_v2_runtime_meshopt_20261208_p03`, exit 0. Node unit suite: 11 passed, 0 failed. Live Apps Script iframe checks: external module loading, bounded binary delivery, request deduplication/cache, missing-asset fallback, Meshopt encoder/decoder initialization, compressed GLB parsing, exact decoded geometry equality and stale-reading suppression. Raw geometry: 648 bytes; compressed geometry storage including padding: 220 bytes (66.0% reduction). Whole original GLB: 2012 bytes; compressed GLB: 2200 bytes. The tiny fixture grows because of extension metadata. Compression should be selected by measured whole-asset size. This test constructs the compressed GLB in memory; it does not publish a compressed production asset. KTX2 transcoding, GPU rendering and physical-device profiling remain unverified. No production integration or deployment changes.

The runtime cache budget covers retained and in-flight raw asset bytes, not decoded CPU/GPU allocations or consumer copies. The prototype currently compares HTTP Content-Length with the expected raw file length; production CDN tests must account for content encoding (the browser-decoded stream length is the authoritative measure).
