# COLD/WATCH · Freezer observation console

The dashboard is a separate **read-only** Apps Script project. It is not the capture scheduler. Closing it does not stop monitoring or email delivery.

## Preview

The private local preview is intentionally excluded from this public repository. `Index.html` is the deployable application; it contains no embedded private photo, credentials or recipient addresses. Only the deployable files belong in Apps Script.

## Deploy or update the dashboard project

1. Create a separate standalone project at https://script.google.com/ (or update the earlier read-only dashboard project, if deployed).
2. Replace `Code.gs` and create/replace the HTML file named `Index` using `Index.html`.
3. In Project Settings enable showing `appsscript.json`; replace it with the supplied manifest. No Advanced Google Sheets service is required. The dashboard uses SpreadsheetApp only for reading the bounded trial range. Google requires the broader spreadsheets OAuth scope for SpreadsheetApp.openById; the dashboard code contains no spreadsheet writes. Drive remains read-only. Do not add the dashboard files to the camera capture project.
4. Set the following private Script Properties:
   - `DASHBOARD_SPREADSHEET_ID`: `<YOUR_PRIVATE_SPREADSHEET_ID>`
   - `DASHBOARD_OWNER_EMAIL`: your own Google account email
   - `DASHBOARD_THRESHOLD`: `79` (display setting only; must match actual alert configuration)
   - `DASHBOARD_SNAPSHOT_FILE_ID`: `<YOUR_PRIVATE_SNAPSHOT_FILE_ID>` (optional; exact existing private JPEG)
5. Deploy as a web app, execute as the accessing user, with access restricted to yourself. Authorize the Sheets scope required by SpreadsheetApp and the read-only Drive scope. For an existing deployment use Manage deployments → Edit → New version. Do not publish to anyone/anonymous. This version deliberately fails closed if the active user's email is not the configured owner.
6. Run `testDashboardConnection` in the editor; verify `DASHBOARD_SYNC_OK`. Open the deployment URL. The log refreshes each minute while the dashboard is visible. The image is a saved snapshot, never continuous video. If the image fingerprint matches a logged observation with a camera time candidate, the dashboard displays that time; otherwise it displays the last file update and labels it unmatched. Dashboard polling does not issue camera commands.

## Current state of image updates

The main branch now includes same-frame publication, compatible with request receipt recovery and the bounded Xiaomi 404 retry. Update the original monitoring project's freezer_integrated_check.gs after deploying the compatible backend. Scheduled captures request the JPEG when FREEZER_CALIBRATION_FILE_ID is configured, unless FREEZER_TRIAL_SNAPSHOT_ENABLED=0. The same private JPEG is overwritten only after telemetry and alerts are committed. The dashboard's DASHBOARD_SNAPSHOT_FILE_ID must refer to that same file. Confirm TRIAL_SNAPSHOT_PUBLISHED and a matching latest log fingerprint. The dashboard labels older, unmatched and freshness-unconfirmed frames instead of presenting them as current. No extra camera capture or trigger is created. Continuous video is not implemented.

This is an experimental system. Do not replace the independent laboratory alarm or monitoring system with it. Image/video privacy must be reviewed separately before granting access to other staff.
