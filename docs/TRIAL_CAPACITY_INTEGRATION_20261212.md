# Scheduler capacity and 72-hour boundary integration — 2026-12-12

Experimental candidate only. The start path now checks physical grid capacity as well as the existing logical row limit before changing scheduling state. It requires at least 865 writable rows (864 five-minute intervals plus one reserve), matching the independent preflight. The original 72-hour cutoff is preserved. The rotation planner remains non-mutating. The isolated suite tests real scheduler functions with mocked Apps Script services, including exact expiry, restart boundaries and capacity parity. It does not authorize automatic continuation, live execution, archive mutation or production deployment.

Known current historical log: 878 data observations (last row 879, grid 1000), insufficient space for another full trial. The original log must be retained. A verified archive and separately approved activation are prerequisites for operational continuation.
