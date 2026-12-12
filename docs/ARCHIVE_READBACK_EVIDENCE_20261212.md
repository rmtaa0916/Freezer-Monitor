# Archive readback evidence — 12 December 2026

Experimental, non-mutating archive comparison. The archive verifier compares all 17 columns, exact ordered rows, typed values, formulas and headers across a source-before snapshot, independent archive readback and source-after snapshot. A formula-bearing log requires review rather than silent conversion. The component rejects mismatches and does not return raw log contents in its evidence summary. The SHA-256 adapter is compatible with Apps Script Utilities.

The result feeds the existing log rotation planner. It does not prove privacy or access identity by itself: these must be checked independently by an authorized storage reader. It does not create archives, change spreadsheet properties, delete rows, authorize renewal or start triggers. Any future archive operation must preserve the original log and integrate history access. The current 878-observation log is represented by a synthetic fixture, not a copied production log.

Run `node --test tests/test_archive_evidence.cjs` in an isolated checkout. No production access is needed.
