# Coldwatch CIP
Cinematic entry layer, not a replacement for monitoring. R01/R03 foundation.
## Contract
The host owns monitoring, renderer, assets and readiness. CIP owns timeline and presentation only. Host supplies onFrame, onEnter and optional onAudio; no duplicate renderer or network calls. Skip is always available; urgent incidents bypass entry. Never display simulated telemetry as live. Audio is opt-in via start gesture; reduced motion bypasses animation. Host must expose operational UI even if CIP fails.
## Plan
1. Inventory real scene and knowledge graph; retain source provenance.
2. Research evidence cards (motion, audio, rendering, accessibility, GPU).
3. Implement timeline foundation and preview.
4. Bind existing scene/camera; no duplicate asset loads.
5. Add licensed audio, actual readiness and seamless handover.
6. Validate on Android, integrate via feature flag, retain rollback.
## Progress
- 2026-12-30: branch created; timeline foundation planned. No production changes.
- Existing Sculta validation box inspected; Zebra/Coldwatch graph source not yet recovered.
