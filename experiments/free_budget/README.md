# Free-tier admission policy (experimental)

A local, offline policy for a single free Render instance. It does not query the billing API, change billing, provision resources, deploy, or suspend monitoring. Integrate it into a future authorized diagnostic admission path before relying on it as automatic enforcement.

Supply recent operator-verified usage observations, measured at a known UTC time. The example assumes calendar-month accounting in UTC; verify the provider's reset boundary when applying it. Admission rejects stale/future observations, paid topology, active billing credentials, nonzero charges, and projected total use beyond 750 instance-hours, 400 build minutes or 4000 MB. The bandwidth and build limits are conservative internal targets, not provider guarantees. The requested workload estimates must be conservative. This policy only admits or rejects experimental work; do not use it to stop essential monitoring or block emergency rollback.

Run locally: `cd experiments/free_budget && python -B -m unittest -q`.

The optional H05 journal status helper exposes only fixed state and validated dimensions, and must be installed in the authorized existing Apps Script project; it does not initiate capture or change the journal.

Test fixtures are synthetic. No account identifiers, actual usage records, tokens or patient data belong here.
