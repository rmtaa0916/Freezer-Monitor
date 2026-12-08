# COLD/WATCH · Freezer observation console

The dashboard is a separate **read-only** Apps Script project. It is not the capture scheduler. Closing it does not stop monitoring or email delivery.

## Preview

The private local preview is intentionally excluded from this public repository. `Index.html` is the deployable application, with the lightweight monitor shown first and the spatial view available through **3D spatial view**; it contains no embedded private photo, credentials or recipient addresses. To regenerate it, run `npm ci` and `npm run build` in `webapp/coldwatch/spatial`. The maintained legacy dashboard shell is in `spatial/base/Index.html`; do not edit the generated `Index.html` by hand.

## Deploy or update the dashboard project

1. Create a separate standalone project at https://script.google.com/ (or update the earlier read-only dashboard project, if deployed).
2. Replace `Code.gs` and create/replace the HTML file named `Index` using `Index.html`.
3. In Project Settings enable showing `appsscript.json`; replace it with the supplied manifest. No Advanced Google Sheets service is required. The dashboard uses SpreadsheetApp only for reading the bounded trial range. Google requires the broader spreadsheets OAuth scope for SpreadsheetApp.openById; the dashboard code contains no spreadsheet writes. Drive remains read-only. Do not add the dashboard files to the camera capture project.
4. Set the following private Script Properties:
   - `DASHBOARD_SPREADSHEET_ID`: `<YOUR_PRIVATE_SPREADSHEET_ID>`
   - `DASHBOARD_OWNER_EMAIL`: your own Google account email (must match the deploying account)
   - `DASHBOARD_ACCESS_MODE`: `PUBLIC` to allow everyone, including signed-out visitors. Omit or set `OWNER_ONLY` to retain the original restriction. The previous `GOOGLE_ACCOUNTS` mode is no longer accepted; explicitly change it to `PUBLIC` when ready to publish.
   - `DASHBOARD_THRESHOLD`: `79` (display setting only; must match actual alert configuration)
   - `DASHBOARD_SNAPSHOT_FILE_ID`: `<YOUR_PRIVATE_SNAPSHOT_FILE_ID>` (optional; exact existing private JPEG)
5. For public read-only access, deploy as a web app with **Execute as Me** (the configured owner), and **Who has access: Anyone** (`USER_DEPLOYING` + `ANYONE_ANONYMOUS` in the manifest). Use Manage deployments → Edit → New version to update the existing URL. Authorize the Sheets and read-only Drive scopes as the owner. Set `DASHBOARD_ACCESS_MODE=PUBLIC` only when ready to publish. Anyone with the URL, including visitors without Google accounts, can read the dashboard telemetry and the configured saved JPEG; neither the underlying spreadsheet nor the Drive file needs public sharing. Review the snapshot for people, patient information or other sensitive material before enabling public access. Omit `DASHBOARD_SNAPSHOT_FILE_ID` if the image should not be displayed. Editor diagnostics remain owner-only. For rollback set `DASHBOARD_ACCESS_MODE=OWNER_ONLY` and redeploy with access restricted to yourself.
6. Run `testDashboardConnection` in the editor; verify `DASHBOARD_SYNC_OK`. Open the deployment URL. The log refreshes each minute while the dashboard is visible. The image is a saved snapshot, never continuous video. If the image fingerprint matches a logged observation with a camera time candidate, the dashboard displays that time; otherwise it displays the last file update and labels it unmatched. Dashboard polling does not issue camera commands. Verify the original account, a separate signed-in account, and a signed-out/incognito browser can read the dashboard and configured snapshot without signing in. Verify non-owner callers cannot invoke owner diagnostics.

## Current state of image updates

The main branch now includes same-frame publication, compatible with request receipt recovery and the bounded Xiaomi 404 retry. Update the original monitoring project's freezer_integrated_check.gs after deploying the compatible backend. Scheduled captures request the JPEG when FREEZER_CALIBRATION_FILE_ID is configured, unless FREEZER_TRIAL_SNAPSHOT_ENABLED=0. The same private JPEG is overwritten only after telemetry and alerts are committed. The dashboard's DASHBOARD_SNAPSHOT_FILE_ID must refer to that same file. Confirm TRIAL_SNAPSHOT_PUBLISHED and a matching latest log fingerprint. The dashboard labels older, unmatched and freshness-unconfirmed frames instead of presenting them as current. No extra camera capture or trigger is created. Continuous video is not implemented.

This is an experimental system. Do not replace the independent laboratory alarm or monitoring system with it. Public dashboard data and any displayed camera snapshot can be copied or redistributed by visitors. Review image content and institutional policy before enabling public access.

## Apps Script rendering compatibility

Production starts with the independent 2D monitor. WebGL initializes only when the viewer selects **3D spatial view**. If WebGL 2 is unsupported, startup fails or the graphics context is lost, the monitor stays available or returns automatically. Reopen spatial view after graphics recovery. All licensed dependencies remain inline; no CDN or extra permission is required. The offline spatial demo keeps its original startup. The full engine remains in the HTML; download size is not reduced. Actual Apps Script deployment and physical-device testing are still required.

### HTML Service parser compatibility

The compiled spatial engine is transported as UTF-8 Base64 in a hidden HTML element. A separate small controller validates its length, decodes it, and inserts a classic script when 3D is requested. This avoids HTML Service rewriting the shader-rich JavaScript bundle. No CDN, eval, or new OAuth permission is required. The controller displays errors rather than leaving the button inert. The encoded artifact is larger than the previous inline bundle; a live deployment is required to confirm delivery.
