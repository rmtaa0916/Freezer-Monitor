# Apps Script cleanup audit

Source snapshot: verified Clasp backup after the diagnostic-only HEAD update (c13). Static references include the dashboard HTML and Code.js. Live trigger inventory and external/manual invocation history are not verified. No removal is authorized by static analysis alone.

| File | Declared functions | Cross-file references | Disposition |
|---|---|---|---|
| freezer_live_test.js | freezerManualCloudTest | None detected | Manual/trigger dependency verification required |
| freezer_staging_transport.js | freezerTestCloudSessionRoundTrip | None detected | Manual/trigger dependency verification required |
| freezer_cloud_camera_check.js | freezerCloudCheckCamera | None detected | Manual/trigger dependency verification required |
| freezer_cloud_frame_check.js | freezerCloudCheckFrame | None detected | Manual/trigger dependency verification required |
| freezer_segment_recognizer.js | freezerDigit, freezerReadTwoDigits, freezerFreshness | freezerFreshness | Retain referenced functions |
| freezer_monitor_policy.js | freezerPolicyConfig, freezerInitialState, freezerMayAttempt, freezerHealth, freezerApplyResult | freezerPolicyConfig, freezerInitialState, freezerApplyResult | Retain referenced functions |

## Safe removal gate

Inspect live project trigger handlers, existing deployments and external callers. Preserve calibration, setup, session recovery and active dashboard entry points. Archive verified obsolete modules in Git before any production source push. Reclone and compare all source files; never remove based solely on static grep.
