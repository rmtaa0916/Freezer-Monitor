# Coldwatch 3D spatial room assets — experimental

Base: stocked-room branch `836895a76e2b95890ac74fe07fb0e91cd8551a09`. The furnishings use the existing scene coordinates, not surveyed facility dimensions. Existing freezer, camera, LCP plaque and stocked Shelf 2 are unchanged. This is a frontend-only candidate, not a production deployment.

## Rebuild
Use Blender 4.3.2 in a dedicated empty output directory:
```
blender -b --factory-startup --python generate_room_assets.py -- /owner-selected/output-directory
```
Each model produces an editable BLEND, independent Z-up OBJ components, strict Sculta assembly, a batched Y-up Blender GLB, and validation measures. Run Sculta 0.4.7 in each generated asset directory with `sculta eval --strict --scene --out <name>-sculta.glb --render <name>-sculta.png <name>.sculta`. For the WASM implementation use the documented rooted MCP import interface. The runtime uses compressed Blender GLB output to retain original PBR and emission materials while Sculta independently checks every physical component. The generated inline module contains the exact compressed GLBs; no separate network asset or new dynamic lights are needed.

## Evidence
Five Blender GLBs, 74 individually validated Sculta components, six room placements. The exact metrics and hashes are in `validation-manifest.json`; full strict component evidence is in `sculta-strict-proof.json`. The referenced Graphify knowledge graph retains original evidence, dimensions and the caveat that the outlet/raceway is illustrative. Two room loader tests, twelve relevant existing tests and Vite build succeeded on the cloud computer. Desktop and mobile-sized Chromium WebGL previews passed on the cloud computer (see browser-preview-proof.json). Physical tablet WebGL timing and actual production rendering remain unverified. The old geometry stays visible until the replacement asset group is ready and precompiled.
