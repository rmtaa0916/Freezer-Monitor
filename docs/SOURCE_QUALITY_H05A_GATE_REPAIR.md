# H05a — exact candidate gate repair

Parent: c676de9b1cf00f21599cfcaf620a51ba5f038220.
Bridge k14 stopped at a Git retrieval timeout; k15 fetched the candidate but failed a source integrity assertion. GitHub diff inspection found trailing whitespace in the H05 test source. This patch removes that whitespace and stores only validated width/height in the journal instead of copying additional server-supplied dimension fields into the persisted record and summary log. A regression test verifies private extra metadata is not retained and completed receipt lookup remains idempotent.

No live capture, package replacement, installation, deployment, or branch promotion. Exact candidate regression and diff checks still required. Full Python integration is blocked by the shared dependency environment.
