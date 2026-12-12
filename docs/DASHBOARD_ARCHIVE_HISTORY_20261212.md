# Owner-only archive history endpoint — 2026-12-12

Experimental dashboard component. The new read-only endpoint getFreezerArchivedHistory is separate from the existing live dashboard reader and available only to the configured owner, even if the existing live dashboard is in public mode. It accepts an explicitly configured list (up to three) of distinct private archived spreadsheets with row count and SHA-256 evidence. Each read checks the schema, formulas, actual archive contents, count, privacy and chronological ordering. Raw notes and storage IDs are not returned. The returned rows are marked historical; liveEvidence is always false.

The capture project and dashboard project are separate Apps Script deployments. The canonical hash encoding is tested for parity. This stage deliberately does not modify the live dashboard API, frontend, deployment, properties or spreadsheet. No archive is configured automatically. A future approved owner-only history view can consume the endpoint without treating archived observations as live readings. The archive retention limit is three per request, not a deletion rule.

Run node --test tests/test_dashboard_archive_history.cjs in a disposable checkout.
