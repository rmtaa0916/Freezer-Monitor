# Coldwatch 2.0 external asset proof of concept

This branch does not replace the production dashboard. The original synthetic GLB fixture proves external binary transport, named-node resolution, PBR material loading, and data binding. It is not the finished Haier model. No real camera frames or monitoring data are included.

Acceptance: browser fetch from a pinned HTTPS revision inside the actual Apps Script iframe; verify bytes and GLB header, parse with Three.js GLTFLoader, resolve named nodes, bind synthetic telemetry, confirm fallback on failures, then test WebGL on physical Android hardware. Raw GitHub is a temporary test endpoint, not the final production CDN. Runtime dependencies must be pinned and vetted; do not expose private data to asset hosts. No monitoring project or production deployment changes.
