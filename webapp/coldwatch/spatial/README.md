# Coldwatch Spatial

A spatial-first experimental candidate for the existing Coldwatch Apps Script dashboard. All operational readings, health and evidence come from the existing dashboard response; WebGL is an interactive illustrative model, not an independent instrument. The freezer is a procedural conceptual exterior visualization, not validated Haier CAD.

## Build and preview

Requires Node.js 20.19+ and npm 10+. Current development environment used Node 20.19.2, npm 10.9.8, and Python 3.13.5. Dependencies are pinned in `package.json` and `package-lock.json`.

```sh
npm ci
npm run build
npm test
npm run test:browser
npm run preview
```

`npm run preview` serves the synthetic, offline-only prototype at `http://127.0.0.1:4173/Coldwatch-Spatial.html`. It does not access `google.script.run` or contact the monitoring service. Open the file directly in a modern browser when no local server is available.

Build outputs:

- `dist/Coldwatch-Spatial.html`: self-contained synthetic demonstration.
- `dist/apps-script/Index.html`: self-contained production presentation page with the Apps Script bridge active.
- `../Index.html`: the canonical Apps Script deployable entry point. It is regenerated from `base/Index.html` on every build and is the file that should be copied into the Apps Script editor.
- `base/Index.html`: the preserved conventional dashboard shell used by the integration build. Edit this source shell only when changing the existing monitoring UI or integration contract.
- `dist/build-report.json`: byte sizes and build details.
- `evidence/screenshots/`: browser-rendered layouts and interaction states. These are viewport simulations, not physical-device captures.
- `evidence/performance-report.json`: headless renderer status and whether valid performance measurements were available.

The browser suite exercises the Xiaomi Pad 8 Pro target at 1600 × 1068 and 1068 × 1600 CSS pixels with DPR 2, and the Infinix GT 50 Pro target at 612 × 1360 CSS pixels with DPR 2. This corresponds to their stated physical resolutions; Native tablet Chrome rendered and captured the earlier review build; corrected portrait-build evidence is recorded separately in the release evidence directories. Physical phone acceptance remains pending.

The Apps Script artifact is measured in dist/build-report.json; see the release package audit for its exact SHA-256 and byte count. Three.js and GSAP are bundled into the HTML with their license notices; no external runtime script, model or texture request is required. Google’s published Apps Script documentation does not specify an individual HTML source-size maximum, so validate the final file in a restricted staging project before adopting it.

## Architecture

- `src/data/adapter.js` maps the existing response and health state into display state. It preserves source rows and threshold and does not manufacture a reading or decide whether to send an alert.
- `src/app.js` owns the Three.js scene, procedural equipment geometry, spatial HUD, five workspaces, camera navigation, hotspots, chart, replay and visibility-aware rendering.
- `src/navigation/workspaces.js` defines the five camera destinations.
- `src/navigation/camera-composition.js` preserves each route's direction and target while fitting the equipment bounds to the current canvas aspect. This guarantees geometric viewport containment; native rendering is still required to check appearance and HUD occlusion.
- `src/hud/hotspot-layout.js` places hotspot labels outside HUD panels and other labels when space permits.
- `src/performance/quality.js` caps pixel ratio based on viewport size and available-device memory hints; `src/performance/context-recovery.js` defines the reduced-quality retry and fallback policy.
- `src/styles.css` defines the spatial shell, tablet/mobile layout, accessibility and the 2D transition.
- `scripts/package-build.mjs` injects the bundled CSS and JavaScript into `base/Index.html`, then writes the production artifact both to `dist/apps-script/Index.html` and the canonical `webapp/coldwatch/Index.html`. This prevents the repository's normal Apps Script entry point from remaining on the conventional dashboard after a spatial build. Synthetic mode is enabled only in the offline artifact.

The incoming dashboard event carries the already-derived frontend health state. The spatial scene changes its light tone from that state; no WebGL code sends alerts. The live HUD and model face show signed Celsius only for current advisory observations; the negative sign is inferred from freezer context, not independently OCR-validated. Unavailable observations are excluded from plotted series but retained in reading history and evidence. No intermediate readings are manufactured. Historical selection retains exact observation identity or clears ambiguity.

The spatial interface starts automatically in the candidate. The legacy dashboard remains an independent fallback; its hidden chart and history are not repeatedly rendered during spatial operation. `2D MONITOR` reveals its history filters, chart, camera viewer and CSV export. If WebGL2 initialization fails or the context is lost, the panel offers the same fallback. A restored context first retries at DPR 1 with shadows disabled; after three context losses, rendering stops and the fallback remains active. On hidden tabs the spatial render loop stops; replay pauses.

## Apps Script integration

No changes were made to `Code.gs`, `appsscript.json`, alert rules, triggers, authorization or snapshot capture. The production bundle embeds the current `Index.html` shell and a classic inline script; it does not require JavaScript modules, external model files, remote fonts or a CDN. The source contains the existing `google.script.run.getFreezerDashboard()` call, its success/failure handlers, timeout and refresh behavior.

For review, inspect `webapp/coldwatch/Index.html` or `dist/apps-script/Index.html`; both are generated from the same production page. For staging:

1. Use a separate Apps Script project/deployment with restricted access, when an authorized staging project is available.
2. Build from this branch and replace only that staging project's `Index.html` content with the repository's `webapp/coldwatch/Index.html` (identical to `dist/apps-script/Index.html`).
3. Keep its `Code.gs`, scopes, execution identity and source spreadsheet consistent with the existing intended integration; do not change sharing to make the test convenient.
4. Verify reads, snapshot display/freshness, errors/recovery, browser console, WebGL2 and the 2D mode in that staging deployment.
5. Roll back by restoring the prior `Index.html` from the reviewed production baseline. No production deployment or staging test has been performed in this worktree.

The checked-in Apps Script manifest currently states anonymous web-app access. That setting was preserved exactly and must not be copied into a private staging deployment without an explicit access decision.

## Rendering and measurement limits

The renderer uses Three.js WebGL2 and OrbitControls. It starts with a bounded device-pixel ratio, low-poly boxes/cylinders and at most a 1024² shadow map. Rendering is on demand, except while camera damping/navigation is active. The renderer exposes frame interval percentiles, draw calls, triangles, textures, estimated display-canvas texture bytes, startup/navigation time and long-task summaries through `window.__COLDWATCH_SPATIAL__.performanceSnapshot()`.

Historical sandboxed headless Chromium evidence used SwiftShader and lost its context during startup, exercising the accessible fallback. Those screenshots do not show a successful 3D render. A previous physical Android session measured zero redraws in a two-second idle sample and active frame intervals; the current artifact requires its own acceptance evidence. These are short observations, not sustained battery or GPU completion measurements.

The December 9 Work-mode environment had a Chromium launcher without its browser binary. The cloud browser could not reach the local preview, and its policy blocked control of the failed page. No alternate browser route was used afterward. See `evidence/work-mode-20261209/verification.json`: 22 unit tests and 30 camera-projection cases passed, but native WebGL, lighting/material appearance, current browser interactions and rendering performance remain unverified. The recorded 400 ms timing fixture demonstrates a statistics correction, not device performance. Active frames above 250 ms are now retained; explicit render-loop pauses separate idle periods. Manual screenshot renders do not enter animation timing statistics.

## Testing

The visible environment candidate adds a recessed freezer bay, blue cabinetry, lower wall panels and stronger directional lighting. See `evidence/visual-environment-wm-b03/` for its same-camera software comparison and acceptance limits: 24 unit tests passed; native WebGL appearance and performance remain open. The scene has 5,520 triangles including contact-shadow planes. Seventeen architectural additions use six static instance batches; these counts are not a device-performance measurement.

- `npm test`: adapter contracts, dynamic threshold/state preservation, unavailable and repeated-time rows, workspace routes, quality caps and WebGL recovery policy.
- `npm run test:browser`: loads the built synthetic HTML, traverses all five workspaces, selects hotspots/history, runs replay controls, checks desktop/tablet/mobile overflow, opens the 2D view, simulates unsupported WebGL and tests context-loss events when the browser creates a context.
- The browser suite now requires retained native WebGL2 by default and tests the actual controller/camera surfaces. Set `COLDWATCH_CHROMIUM` to an installed Chromium executable. `COLDWATCH_REQUIRE_WEBGL=0` permits fallback-only checks; that mode cannot satisfy native rendering acceptance. Reports distinguish CPU render submission time from GPU completion and retain the reported renderer identity. The revised browser assertions have passed syntax validation; execution is pending a supported browser.
- `python tests/coldwatch_ui_smoke.py --spatial --chromium /usr/bin/chromium` extends the existing 144-case dashboard smoke matrix to the generated Apps Script bundle and checks that the spatial readout follows each monitoring state. It requires Python Playwright; the default command still targets the original 2D dashboard.

Browser screenshots are synthetic and contain no live sheet values or private snapshots. The headless Chromium environment was not a physical Android performance test.

## Release review checkpoint

The candidate HTML is not deployed. See evidence/spatial-release-q05/package-audit.json for exact packaging integrity and rollback provenance. The restricted Apps Script staging deployment, live-data verification and production approval are separate gates. Do not copy anonymous access settings into staging.
