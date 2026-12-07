# Freezer Monitor

Experimental Google Apps Script modules for two-digit freezer display recognition and monitoring.

## Installation

Copy the three `.gs` files into the same private Apps Script project. The `.js` files are offline Node.js tests, not Apps Script source.

## Tests

Run `node test_freezer_cloud_oauth.js` and `node test_freezer_monitor_policy.js` from the repository directory.

## Status

Prototypes only. Live Xiaomi OAuth authorization, fresh image acquisition and decoding, display calibration, scheduling, Sheet writes and notification delivery require integration and validation. No real credentials are included. Do not install production triggers until acceptance testing is complete. No tablet watcher or ECLIPSE dependency is intended in the final cloud architecture.
