# Coldwatch 3D spatial room assets — experimental

Base: the verified stocked-room branch `836895a76e2b95890ac74fe07fb0e91cd8551a09`. These CAD-like room furnishings are illustrative representations based on the existing scene's coordinates, not surveyed facility dimensions. The freezer, camera, LCP plaque, Shelf 2 stock and existing monitoring backend are unaffected.

## Rebuild

Run Blender 4.3.2 (factory-startup, headless, dedicated empty output directory):
```
blender -b --factory-startup --python generate_room_assets.py -- /owner-selected/output-directory
```
Outputs: each asset has editable BLEND, material-separated metre/Y-up OBJ meshes, Sculta assembly, Blender GLB, validation measures, and the overall placement manifest. On the tablet, evaluate each generated `.sculta` using `sculta eval --strict --out <name>.sculta.glb --render <name>.png <name>.sculta` in its own asset directory. Check actual results before merging anything. Keep original photographs distinct from inferred hardware and dimension assumptions. Use the stable reference graph IDs to add evidence as the model advances.

The optional outlet/raceway is visual context only, not a verified real facility feature. Preserve existing wall planes and skirting until their geometric replacement is measured; avoid adding fake instruments, new lights, or a separate tab. The Blender output batches static surfaces by material after saving the editable model. Runtime integration should use existing inline GLB loading and preserve the original procedural fallbacks until all replacement models successfully load and prewarm.

No generated asset, live renderer timing, or deployment is claimed by this source checkpoint.
