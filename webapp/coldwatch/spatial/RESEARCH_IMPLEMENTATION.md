# Spatial research and implementation ledger

Research is limited to sources that affected the implementation or a documented decision. The project does not claim a percentage-coverage score.

| Area | Verified source / finding | Implementation decision |
| --- | --- | --- |
| Apps Script HTML Service | Google HTML Service pages run in an iframe sandbox. Active resources should use HTTPS; `google.script.run` is asynchronous and should use success/failure handlers. Multiple HTML resources are supported. | Keep bundled dependencies inline; retain the existing asynchronous bridge, timeout and backend contracts. No external runtime fetch is added. A single-file output is measured instead of inventing an Apps Script HTML byte ceiling. |
| WebGL | Three.js WebGLRenderer uses WebGL 2; WebGL 1 has been removed from current releases. | Check renderer initialization, catch unsupported/context-loss cases, preserve readable HTML state and provide the existing 2D monitor. |
| WebGPU | Three.js documents WebGPU rendering as experimental; WebGL2 remains the ordinary renderer path. | No WebGPU code path in this version. |
| Freezer specification | Manufacturer DW-86L728J/JA specification sheet and newer product brochure provide different external/packed dimension descriptions. | Use an approximately 1.05 × 1.98 × 0.96 m outer silhouette as visual guidance, label as conceptual, and avoid claiming CAD accuracy or modeling internal hardware. No manufacturer photo is redistributed. |
| Rendering efficiency | WebGL render and browser graphics memory are constrained on mobile devices. | Low-poly procedural cabinet, small display canvas, capped DPR, bounded shadows, render-on-demand, and `visibilitychange` suspension. Physical-device profiling remains required. |
| Motion and controls | Native Web Animations, GSAP and OrbitControls support coordinated browser-side motion and pointer/touch camera control. | Use GSAP only for short interruptible camera transitions; OrbitControls manages drag/pinch/wheel. Keyboard buttons and arrow-key alternatives are present. `prefers-reduced-motion` shortens routes. |
| Asset licensing | Three.js is MIT licensed. GSAP 3.15.1 uses the Standard “No Charge” license, which permits use in web applications; its visual no-code animation-builder restriction does not apply to this dashboard. | Bundle dependencies with no runtime downloads; include third-party notices and pinned versions. Procedural geometry avoids unlicensed model/image reuse. |

Primary sources:

- [Apps Script HTML restrictions](https://developers.google.com/apps-script/guides/html/restrictions)
- [Apps Script client/server communication](https://developers.google.com/apps-script/guides/html/communication)
- [Apps Script HTML best practices](https://developers.google.com/apps-script/guides/html/best-practices)
- [Apps Script quotas](https://developers.google.com/apps-script/guides/services/quotas)
- [Apps Script project files](https://developers.google.com/apps-script/guides/projects)
- [Three.js WebGLRenderer](https://threejs.org/docs/pages/WebGLRenderer.html)
- [Three.js WebGPU renderer notes](https://threejs.org/manual/pages/webgpurenderer.html)
- [Three.js license](https://github.com/mrdoob/three.js/blob/dev/LICENSE)
- [GSAP Standard “No Charge” license](https://gsap.com/standard-license/)
- [Haier Biomedical DW-86L728J/JA specification](https://haiermedical-us.oss-us-west-1.aliyuncs.com/upload/asset/20220818/-86%C2%B0C%20ULT%20Freezer%20DW-86L728J%26728JA%2060HZ%20%202022.07.15_%E5%A4%8D%E5%88%B6.pdf)
- [Haier Biomedical product-family brochure](https://haiermedical-us.oss-us-west-1.aliyuncs.com/upload/asset/20241030/USA%20Product%20Family%202024.04.pdf)

## Unverified research questions

- Whether Apps Script's editor/deployment accepts this exact 756 KB inline HTML artifact in the connected project.
- Whether every target Android Chrome version permits stable WebGL2 rendering under the deployed HTML Service iframe.
- Real device startup, frame interval, input latency, GPU memory and battery impact.
