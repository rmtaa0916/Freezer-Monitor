# Archived history user interface — experimental

The source shell now includes a separate owner-only archive panel. It is hidden until the normal live dashboard response establishes that the active viewer is the configured owner. The actual server endpoint still independently checks authorization. Archive requests are on demand and bounded, use their own request generation and pagination, clear on access loss or failure, and never replace live rows, camera freshness, trends, or alert state. Historical temperatures remain advisory. No archive is automatically created or configured.

This commit changes the source shell and read-only API capability indicator only. The packaged dashboard must be rebuilt with the existing engine preserved, and browser acceptance remains separate. The test suite exercises the actual UI functions with DOM and Apps Script fixtures; it does not establish browser layout or production deployment.
