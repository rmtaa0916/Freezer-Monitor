# Physical device acceptance

Use a **new, separate Apps Script project**, not the monitoring or production dashboard project.

1. Copy `device-check/Code.gs` into the new project's Code.gs.
2. Create HTML file Index and copy `device-check/Index.html`.
3. Deploy as a web app for yourself (or intended testers) only. Use the new URL on the Xiaomi Pad and Infinix phone, preferably regular Chrome.
4. Run device check and save the JSON report. Test the synthetic toggle.
5. Verify `webgl2`, `rendered`, `materialBinding`, `syntheticBinding`, and `contextLost: false`. FPS is a two-second fixture benchmark, not a production estimate.

The prototype reads only synthetic public assets pinned to a specific commit. It never contacts the monitoring service or reads the private spreadsheet. The CDN imports are experimental and must be replaced by a vetted build for production. No change to the production webapp.
