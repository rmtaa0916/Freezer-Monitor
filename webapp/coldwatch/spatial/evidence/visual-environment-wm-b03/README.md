# Visible laboratory environment candidate

Baseline: `ada5571c44d9c8c7759eb5404d05f52f9872b77f` on `coldwatch-haier-model-poc`.

The candidate adds a recessed freezer bay, washable lower wall panels and protection rails, blue recessed bench doors, and tall laboratory storage with brushed pulls and a recessed plinth. Opaque window finishes receive broader highlights. The illustrative layout label remains in the interface. No actual facility configuration or live equipment state is inferred from these assets.

Lighting retains four lights and one optional 1024² shadow map. Lower diffuse fill and stronger directional light provide more separation between surfaces. Existing status-dependent light colors remain unchanged. Seventeen added boxes share a unit cube in six static instance batches. Total scene geometry rises from 5,316 to 5,520 triangles, including contact-shadow planes. These are geometry counts, not measured draw-call, FPS or battery results.

`comparison.png` shows the same camera pose before and after using actual geometry and canvas textures. The offline rasterizer approximates diffuse lighting; it does not implement native WebGL, Three.js PBR, ACES tone mapping, full shadow maps, or the interactive HUD. It is visual evidence of the authored geometry/texture changes only. `software-preview.json` records exact source hashes, original emblem hash, geometry counts and pixel differences. The lighting changes have not passed native appearance acceptance.

Verification:

- 24 unit tests passed, including camera containment, laboratory ray picks, equipment geometry, monitoring adapter semantics, fallback policy and bounded lighting/instance budgets.
- Build passed; canonical `webapp/coldwatch/Index.html` equals generated `dist/apps-script/Index.html`.
- Freezer, observation-camera and plaque construction match the baseline exactly. The original LCP emblem data URI is unchanged.
- Monitoring data, conventional dashboard, recovery policy, action registry and backend files are unchanged. No monitoring readings were invented for application data; preview images use a labeled synthetic −82°C display.

Bridge was reloaded. Read-only request `coldwatch_visual_context_20261209_wm_b01` completed with context SHA-256 `00e957516468bc76d78769119bbf01d8e803bd6fa5ee0aadcbd250052ed70329`; `coldwatch_visual_browser_evidence_20261209_wm_b02` recovered its WebGL evidence excerpt with the same hash. These receipts establish context recovery, not execution or browser validation of this candidate. The managed restrictions on browser/device automation were preserved. Historical native reports in the repository are marked NOT_VERIFIED and do not certify this candidate.

Remaining gates: native WebGL appearance, material response, responsive HUD occlusion, actual pointer interactions, current 144-case browser matrix, renderer timings and physical Android acceptance. Production main and Apps Script deployment remain untouched.

Reproduce the offline comparison from the spatial directory with Three.js dependencies installed and a trusted local `@napi-rs/canvas` module:

```sh
COLDWATCH_CANVAS_MODULE=/path/to/@napi-rs/canvas node tests/lab-software-preview.mjs
```

This optional review tool does not add canvas to the application bundle or open a browser. Historical browser-based CPU preview scripts do not support the added instanced geometry; use this comparison for the current scene.
