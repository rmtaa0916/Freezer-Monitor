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

The existing calibration JPEG is historical unless the monitor publishes a new one. The UI does not start a new capture. A staged branch, `coldwatch-snapshot-preview`, contains an optional same-frame publication feature: https://github.com/rmtaa0916/Freezer-Monitor/tree/coldwatch-snapshot-preview . It is NOT deployed or enabled in the running 72-hour trial. The branch includes an optional authenticated response field in the cloud backend and a private JPEG overwrite after the scheduled log/alert path. Existing clients continue to request metadata only. Before activating: run the full backend test suite, deploy the compatible backend, update the capture script, explicitly set `FREEZER_TRIAL_SNAPSHOT_ENABLED=1`, and check a successful log plus matching image fingerprint. Disable this property to stop image publishing. Do not enable the property against the old backend. Drive may retain prior file revisions under its normal retention policy. No new camera streams are required by the staged feature. Continuous video is not implemented.

This is an experimental system. Do not replace the independent laboratory alarm or monitoring system with it. Image/video privacy must be reviewed separately before granting access to other staff.
