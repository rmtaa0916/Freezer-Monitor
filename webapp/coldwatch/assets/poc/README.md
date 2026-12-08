# Coldwatch 2.0 external asset proof of concept

This branch does not replace the production dashboard. Original synthetic GLB, SVG surface texture and 2x2 Radiance HDR fixtures test external binary transport, named-node resolution, PBR materials, and data binding. They are not final design assets. No camera frames or private monitoring data are included.

The first live Apps Script iframe test at 520e91b94686197fe77c709de24a7937aaea7ded verified HTTP 200, 2012 bytes, GLB header, named nodes, PBR materials, GLTFLoader parsing, synthetic binding and missing-asset rejection. Headless WebGL context creation failed, so rendering and physical device performance remain unverified.

Next acceptance: verify external SVG and HDR loading, asset manifest validation, real WebGL on Android, and compressed GLB / KTX2 transcoding. Raw GitHub is a temporary test endpoint, not the production CDN. All production dependencies must be pinned and vetted. The monitoring project and main deployment remain unchanged.
