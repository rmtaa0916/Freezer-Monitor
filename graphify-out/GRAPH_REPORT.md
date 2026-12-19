# Coldwatch / Freezer Monitoring code map

Source revision: 66fcfa55b9b32f6afdcefd8999483655b03c3f53
Source inventory SHA-256: 2f8a1f9174f42fd962d7a7905532e8b2a1f96d8d9d38277dd4c14769a087a27e
Extractor: Graphify 0.9.131; local AST only, no model backend.

106 tracked files, 972 nodes, 2392 edges.

## Coverage

- webapp/coldwatch/: 26 files
- cloud/: 67 files
- tests/: 2 files
- Root freezer scripts: 11 files

This maps the public repository code; it does not claim exact parity with the live app.
It does not index live Apps Script projects, cameras, footage, Sheets or sensor readings,
credentials, operational receipts, experiments or runtime configuration files.
Static edges can miss Apps Script globals, template dispatch, and dynamic calls.
Check the source and the actual deployed revision before making changes.

## Start here

- Apps Script web entry: explain doGet and verify the source path.
- Scheduled refresh and alerts: query freezerScheduledTrialTick.
- Cloud capture and dashboard: trace the checked-in module boundary.
- Use the matching Git revision; rebuild after the tracked source changes.
