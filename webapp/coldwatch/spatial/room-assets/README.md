# Catalog-sized room candidate

This candidate integrates four direct native Sculta 0.4.7 manufacturer-reference alternatives into the prior illustrative Coldwatch room. Nominal manufacturer sizes are retained: DAHLIA 1200×750×850, DHJ construction 1020×2163/60 frame, CRWR 1500×1000×60, CRG24 1219.2×609.6×114.3 mm. It is an illustrative placement proposal, not a measured as-built design. See validation-manifest.json and reference-graph.json for exact source provenance and component metrics. Reversible source-only experiment; no production deployment.

## Fit and placement

- DAHLIA deeper by 150 mm than prior cabinet placeholder; center at (-2.12, .055, -.98), nominal extents x [-2.72,-1.52], z [-1.355,-.605] stay in the illustrative boundary, clear of central freezer and side wall. Existing backsplash and LCP plaque retained.
- DHJ cutout in rear wall x [1.35,2.37], y [.055,2.218]. It exceeds old placeholder dimensions but fits between original side wall and rail. Rear skirting interrupted at actual door opening. No threshold and no invented adjacent interior.
- CRWR cutout in side return z [-.52,.98], y [1.26,2.26]. Single 1500mm transparent pane product replaces arbitrary 1880mm double-panel placeholder; no artificial stretching or fabricated mullion.
- CRG24 two positions x -2.45,1.65, z -.72. Ceiling panel y 3.0105, nominal 568.325 mm housing cutouts. Face flange overlaps cutout. Housing top remains below illustrative wall top.
- Existing freezer, camera rig, LCP plaque, stock 17 boxes/1,139 mapped slots and PAXgene rack data, interactions, monitoring, OCR, capture, alert thresholds untouched. Static room lights do not add dynamic light sources or camera views.

## Validation
Node actual GLTFLoader decoded four exact SHA-pinned GLBs; 5 placements, 26 original named fallbacks visible until complete model commit, 45 material-group/architectural meshes, geometry unchanged in stock/equipment modules. Vite 33 modules and JS syntax succeeded; actual device WebGL performance and physical room dimensions not established. Single app.js change asks renderer to refresh static shadow map after room commit. Three.js runtime optical finish draws on existing labware roughness/mipmapped grain approach; clear-glass appearance is bounded alpha approximation, not ray-traced refraction or photographed neighboring room. No new browser interaction or production authority.

The separately generated contextual EGL illustration renders actual existing camera/room/Sculta freezer geometry with fitted catalog assets; partial bitmap textures are omitted or reconstructed from existing source only, so it is not a live dashboard screenshot or proof of stock interaction. The HTML packaged in the preview uses full original source textures and inventory code; production webapp not overwritten.

## Rebuild
Use existing dependency lockfile and `npm run build` in a separate candidate copy; package-build emits demo HTML and Apps Script candidate. This branch commits source/manifest only, not deployment HTML or public reference captures. Sculta geometry sources under sculta-native-room-alternatives. Previous browser-preview-proof and legacy generator are historical, not proof of this candidate. 

## Floor-only optical refinement
Actual site photo shows warm neutral-gray fine speckle, narrow seam and reflected overhead illumination. Three clean floor patches had approximate high-frequency luminance residual SD 2.2–2.6/255, not a measured albedo or material specification. Refined candidate uses a restrained warmer base, dielectric physical material with provisional clearcoat and one shared mipmapped detail texture for relief/roughness. Existing seam, grounding, camera and freezer remain intact; no new geometry or lights. No evidence of sink, stool, duct or further storage in the current scene, so these remain unplaced. Rail/backsplash dimensions and material remain illustrative, as the photo does not establish their construction. Source build and one targeted material test passed; live optical appearance remains unverified.
