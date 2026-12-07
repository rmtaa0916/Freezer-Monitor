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
   - `DASHBOARD_OWNER_EMAIL`: your own Google account email (must match the deploying account)
   - `DASHBOARD_ACCESS_MODE`: `GOOGLE_ACCOUNTS` to allow any signed-in Google account; omit or set `OWNER_ONLY` to retain the original restriction. Set this only after verifying the signed-in-only deployment.
   - `DASHBOARD_THRESHOLD`: `79` (display setting only; must match actual alert configuration)
   - `DASHBOARD_SNAPSHOT_FILE_ID`: `<YOUR_PRIVATE_SNAPSHOT_FILE_ID>` (optional; exact existing private JPEG)
5. For all-account access deploy as a web app, **Execute as Me** (the deploying owner), and **Who has access: Anyone with Google account** (`USER_DEPLOYING` + `ANYONE` in the manifest). Never select anonymous/public access (`ANYONE_ANONYMOUS`). For an existing deployment use Manage deployments → Edit → New version; retain the existing deployment URL. Authorize the Sheets and read-only Drive scopes as the owner. Google enforces sign-in at the deployment boundary; external viewer email can be blank in owner-execution mode. After confirming the signed-in-only deployment, set `DASHBOARD_ACCESS_MODE=GOOGLE_ACCOUNTS`. Anyone with a Google account and the URL can then read the dashboard telemetry, without sharing the underlying spreadsheet. The camera snapshot and editor diagnostics remain owner-only. For owner-only rollback set `DASHBOARD_ACCESS_MODE=OWNER_ONLY` and redeploy with access restricted to yourself. Never enable anonymous access: the server cannot independently distinguish anonymous from identity-hidden signed-in callers in owner-execution mode.
6. Run `testDashboardConnection` in the editor; verify `DASHBOARD_SYNC_OK`. Open the deployment URL. The log refreshes each minute while the dashboard is visible. The image is a saved snapshot, never continuous video. If the image fingerprint matches a logged observation with a camera time candidate, the dashboard displays that time; otherwise it displays the last file update and labels it unmatched. Dashboard polling does not issue camera commands. Verify the original account, a separate signed-in Google account, and a signed-out browser (must be prompted to sign in or denied). Verify the external account cannot retrieve the snapshot or invoke owner diagnostics.

## Current state of image updates

The main branch now includes same-frame publication, compatible with request receipt recovery and the bounded Xiaomi 404 retry. Update the original monitoring project's freezer_integrated_check.gs after deploying the compatible backend. Scheduled captures request the JPEG when FREEZER_CALIBRATION_FILE_ID is configured, unless FREEZER_TRIAL_SNAPSHOT_ENABLED=0. The same private JPEG is overwritten only after telemetry and alerts are committed. The dashboard's DASHBOARD_SNAPSHOT_FILE_ID must refer to that same file. Confirm TRIAL_SNAPSHOT_PUBLISHED and a matching latest log fingerprint. The dashboard labels older, unmatched and freshness-unconfirmed frames instead of presenting them as current. No extra camera capture or trigger is created. Continuous video is not implemented.

This is an experimental system. Do not replace the independent laboratory alarm or monitoring system with it. Image/video privacy must be reviewed separately before granting access to other staff.
