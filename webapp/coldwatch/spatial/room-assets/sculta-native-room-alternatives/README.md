# Native Sculta manufacturer-reference alternatives

All assets are independent alternatives, not runtime replacements. No room fit, installed LCP identity, monitoring/backend activity, or production deployment is asserted.

| Product | Exact catalog nominal dimensions (mm) | Native components / triangles | Fit vs existing illustrative room |
|---|---|---:|---|
| Oriental Giken DAHLIA W_DHS-1200-BA no-rack | 1200 W × 750 D × 850 H | 23 / 4,292 | +150 depth |
| FlaktGroup DHJ right-hinged, 900 clear | 1020 construction W × 2163 H; 60 frame and leaf; 400×900 vision | 59 / 19,896 | +120 width, +63 height |
| FlaktGroup CRWR | 1500 W × 1000 H × 60 D; two 4mm panes | 8 / 216 | -380 width, -60 height |
| Signify Day-Brite CRG24-454HO-UNV-A-2/2-EB | 1219.2 L × 609.6 W × 114.3 H | 60 / 14,244 | +24.2 length, +14.6 width, +29.3 height |

Sources and exact page-capture hashes in ../reference-graph.json. Manufacturer pages are retained privately; no raw catalog page is published here. DAHLIA manufacturer's family photo and front/side drawing were compared; rear/underside remain unobserved. DHJ p7 drawing description and p6 technical data support 3 TB4-style hinges, right-hand opening, no sill, double glazing, EPDM and drop seal; p7 visual screenshot unavailable and small hardware shapes are proportional approximations. CRWR catalogue p28–29 supports 60mm aluminum frame, dual 4mm glass and white silicone seal; model section geometry is a simplified visible-profile representation, not fully dimensioned extrusion. CRG p1 photo and order example, p2 cross-section support welded housing, acrylic lens, four 54W TL5 HO lamps, retention channels, neoprene, concealed hinges and flattened 7/8in knockouts. Minor hardware/finish dimensions are estimated; concealed ballast internals are not copied or claimed exact.

All four geometry models are directly authored using Sculta 0.4.7, no Blender, imported meshes, geometric decimation or model size scaling. Strict native exports passed without warnings/approximate boolean. To reproduce `sculta eval --strict --scene --pivot origin --out <name>.glb --render <name>-quad.png --view quad --size 1536 <name>.sculta`.

Optical inspection: EGL 1.5 Mesa llvmpipe OpenGL ES 3.2, exact exported GLB mesh import; 2304 supersampled to fixed 1536, physically based approximation with soft shadow, directional key/fills, environmental reflection approximation and subtle deterministic procedural surface grain. No scanned material textures are available. Glass uses approximate Fresnel blending rather than ray-traced refraction. `render-sculta-egl.py` is a rendering-only, standalone reproducible inspection tool; execute `python render-sculta-egl.py dahlia-w-dhs-1200-ba:iso flakt-dhj-900-clear:iso flakt-crwr-1500x1000:iso signify-crg24-454ho:under signify-crg24-454ho:internal` where Mesa EGL, OpenGL ES, NumPy, Pillow exist. The "internal" view hides only the acrylic lens during presentation; it is not a different physical model.

`reference-optics.mjs` stages compatible Three.js viewer finish variation from the prior labware calibrated-optics approach. JavaScript syntax checked; actual WebGL execution not verified because cloud Chromium executable was unavailable. EGL renders are separate offline PBR presentation, not a live app/WebGL or physical tablet performance measurement. No unsupported material measurement/photorealism claim. Compare private manufacturer evidence and physically check existing room fit before integrating.

GLB digests:
- dahlia-w-dhs-1200-ba: `47d00eab5a40270330e1b4045fbf5a96f24bc58b4765ee6394f96b36a3a41870`
- flakt-dhj-900-clear: `18dc51f405d0678465a31e2ab115dd28f20d7b65b75b29cf6981a3c281efd17b`
- flakt-crwr-1500x1000: `f039c35db92adb69bb14a1c3e4e286fd836d7414b9a124856fbabb0895c777e3`
- signify-crg24-454ho: `49f9e79cc0f94a654f54515ba22d30be3402b2a0e8ec130f9666273da6a61449`
