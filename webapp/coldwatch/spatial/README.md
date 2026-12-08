# Coldwatch Spatial

An experimental 3D presentation layer for the existing Coldwatch Apps Script dashboard. The WebGL scene is decorative and interactive; all operational status and history continue to come from the current dashboard response. The freezer is a procedural conceptual exterior visualization, not validated Haier CAD.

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

The browser suite exercises the Xiaomi Pad 8 Pro target at 1600 × 1068 and 1068 × 1600 CSS pixels with DPR 2, and the Infinix GT 50 Pro target at 612 × 1360 CSS pixels with DPR 2. This corresponds to their stated physical resolutions; Android Chrome has not yet been tested on either device.

The apps-script artifact is 760,151 bytes (about 760 KB; 212,742 bytes gzip) in the current build. Three.js and GSAP are bundled into the HTML with their license notices; no external runtime script, model or texture request is required. Google’s published Apps Script documentation does not specify an individual HTML source-size maximum, so validate the final file in a restricted staging project before adopting it.

## Architecture

- `src/data/adapter.js` maps the existing response and health state into display state. It preserves source rows and threshold and does not manufacture a reading or decide whether to send an alert.
- `src/app.js` owns the Three.js scene, procedural equipment geometry, spatial HUD, five workspaces, camera navigation, hotspots, chart, replay and visibility-aware rendering.
- `src/navigation/workspaces.js` defines the five camera destinations.
- `src/hud/hotspot-layout.js` places hotspot labels outside HUD panels and other labels when space permits.
- `src/performance/quality.js` caps pixel ratio based on viewport size and available-device memory hints; `src/performance/context-recovery.js` defines the reduced-quality retry and fallback policy.
- `src/styles.css` defines the spatial shell, tablet/mobile layout, accessibility and the 2D transition.
- `scripts/package-build.mjs` injects the bundled CSS and JavaScript into `base/Index.html`, then writes the production artifact both to `dist/apps-script/Index.html` and the canonical `webapp/coldwatch/Index.html`. This prevents the repository's normal Apps Script entry point from remaining on the conventional dashboard after a spatial build. Synthetic mode is enabled only in the offline artifact.

The incoming dashboard event carries the already-derived frontend health state. The spatial scene changes its light tone from that state; no WebGL code sends alerts. The instrument face shows the exact recognized two digits only when the existing dashboard marks the newest observation current and advisory. It displays no inferred minus sign or unit. Historical unavailable rows remain gaps in the trend. Duplicate timestamps remain distinct through row-index selection.

The legacy dashboard remains in the document so its current controls and code remain available. `2D MONITOR` reveals its history filters, chart, camera viewer and CSV export. If WebGL2 initialization fails or the context is lost, the panel offers the same fallback. A restored context first retries at DPR 1 with shadows disabled; after three context losses, rendering stops and the fallback remains active. On hidden tabs the spatial render loop stops; replay pauses.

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

The current sandboxed headless Chromium build can initialize WebGL through SwiftShader, but the context is repeatedly lost during startup and the app correctly switches to its accessible 2D fallback. Its screenshots therefore do not show a successful 3D render, and its frame timings are not valid performance evidence. Physical Android WebGL behavior and performance require the target device. Do not interpret the headless fallback screenshots as 3D render evidence.

## Testing

- `npm test`: adapter contracts, dynamic threshold/state preservation, unavailable and repeated-time rows, workspace routes, quality caps and WebGL recovery policy.
- `npm run test:browser`: loads the built synthetic HTML, traverses all five workspaces, selects hotspots/history, runs replay controls, checks desktop/tablet/mobile overflow, opens the 2D view, simulates unsupported WebGL and tests context-loss events when the browser creates a context.
- `python tests/coldwatch_ui_smoke.py --spatial --chromium /usr/bin/chromium` extends the existing 144-case dashboard smoke matrix to the generated Apps Script bundle and checks that the spatial readout follows each monitoring state. It requires Python Playwright; the default command still targets the original 2D dashboard.

Browser screenshots are synthetic and contain no live sheet values or private snapshots. The headless Chromium environment was not a physical Android performance test.
