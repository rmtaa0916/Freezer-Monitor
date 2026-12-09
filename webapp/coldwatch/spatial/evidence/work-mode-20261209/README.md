# Work-mode verification checkpoint

Requested checkpoint: `6572674b59ea9e9a10d16d686dcc3b831b996853`.
Reconciled branch head: `e971c47e51e56831538d619a5fed9b513aa82a1f`, its direct descendant.
Production main observed at `3615fb421d3f7cd5bc68705dcd451d549eec5582`.

Verified changes:

- Camera distance adapts to the canvas aspect, keeping both equipment bounds within 88% of the normalized viewport extents. Thirty combinations cover five workspaces and six canvas sizes. Route targets, directions, freezer/camera geometry and plaque construction remain unchanged.
- Frame statistics retain long active frames. The deterministic 0/400/800 ms fixture previously dropped both intervals and now records two 400 ms intervals. Explicit idle boundaries and manual screenshot renders are excluded. This is a statistics regression check, not a rendering benchmark.
- Browser assertions match signed temperatures, spatial startup and the two operational equipment targets. Native WebGL is required by default. Renderer identity, camera/lighting configuration and idle redraw checks are available for the next supported browser run. Browser test execution remains pending; syntax validation passed.

Validation: 22 unit tests passed, build passed, generated and canonical Apps Script HTML are identical, and the decoded deployment payload compiles. The original emblem data URI, protected equipment/plaque source, monitoring adapter, fallback policy, equipment-action registry and conventional dashboard source match the reconciled baseline. Exact hashes, projections and sizes are in `verification.json`.

The local Chromium launcher could not execute because its binary is absent. The Work-mode cloud browser returned `ERR_CONNECTION_REFUSED` for the local preview; policy then prevented control of the failed page. No restriction was bypassed. Native appearance, responsive HUD occlusion, actual rendering timings, the 144-case browser matrix and physical Android acceptance remain open. Existing historical screenshots and browser results do not certify this candidate.

Lighting/material values were preserved because native visual verification was unavailable. No Apps Script deployment, production change, tablet browser control, Bridge activation or competing watcher was performed. The experimental source can be rolled back to the reconciled branch head above.
