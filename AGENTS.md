# Freezer Monitoring development context

- Start with [the Graphify code map](graphify-out/GRAPH_REPORT.md). If the CLI is available, use focused queries before opening many files. Useful starting points include `doGet` and `freezerScheduledTrialTick`.
- This graph covers public repository code and tests. A graph edge is not proof of live behavior. Confirm important findings against the source and verify deployment versions separately.
- Do not index private configuration, camera feeds, readings, credentials, cloud logs, or operational receipts. Rebuild from committed code with `graphifyy==0.9.131` and `python3 tools/rebuild-graphify.py`. Rebuilding does not change or deploy the app.
