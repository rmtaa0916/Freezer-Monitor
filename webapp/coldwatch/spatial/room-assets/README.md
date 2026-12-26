# Coldwatch 3D spatial room assets — experimental reference-led revision

Base: stocked-room branch `836895a76e2b95890ac74fe07fb0e91cd8551a09`. The user requested actual online references, not invented objects. See [REFERENCE_LEDGER.md](REFERENCE_LEDGER.md): published LCP lab photos, real analogous freezer room installations and identified manufacturer product drawings. Actual Coldwatch freezer room dimensions/installed hardware remain unverified. Preserve freezer, camera, LCP plaque, stocked Shelf 2 and monitoring backend.

## Rebuild
Use Blender 4.3.2 in a dedicated empty output directory:
```
blender -b --factory-startup --python generate_room_assets.py -- /owner-selected/output-directory
```
Each model produces an editable BLEND, independent Z-up OBJ components, strict Sculta assembly, a batched Y-up Blender GLB, and validation measurements. Run Sculta 0.4.7 in each generated asset directory with `sculta eval --strict --scene --out <name>-sculta.glb --render <name>-sculta.png <name>.sculta`. For WASM use the documented rooted MCP interface. The runtime uses compressed Blender GLB output to retain original PBR/emission materials; Sculta verifies each separate manufactured component. No added dynamic lights or network assets.

## Evidence
Four reference-led models, 88 strictly validated Sculta components, five room placements. The unsupported generic outlet/raceway was removed from the revised room. The exact metrics and hashes are in [validation-manifest.json](validation-manifest.json); strict component evidence is in [sculta-strict-proof.json](sculta-strict-proof.json); the [reference graph](reference-graph.json) retains source provenance and provisional dimensions. Two room loader tests, twelve existing tests and Vite build passed. Desktop and mobile-shaped cloud Chromium rendered the four new assets, original freezer/camera and stocked counts intact. Physical tablet GPU timing and production rendering are unverified. Existing fallback geometry stays visible until the detailed replacement is completely loaded and precompiled.
