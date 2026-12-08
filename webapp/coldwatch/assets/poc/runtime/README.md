# Layer 3: asset runtime and semantic scene foundation

This experimental layer adds a reusable bounded asset downloader (immutable descriptors, HTTPS, no credentials, no redirect, exact length and format validation, optional SHA-256, deduplication, bounded cache, explicit fallback), and a semantic scene contract for equipment, camera observation, room, and six functional workspaces.

Asset descriptors are supplied by a reviewed build; do not trust an arbitrary remote manifest. The host and immutable revision are set by the caller. Synthetic fixtures are not operational data. Actual display digits remain separate from unknown door, compressor, power and internal temperature states.

Run `node --test webapp/coldwatch/assets/poc/runtime/*.test.mjs`. The module is not connected to the production application. Meshopt and GPU texture transcoding are independent acceptance gates. A semantic scene contract is a design foundation, not a completed model or visual redesign.
