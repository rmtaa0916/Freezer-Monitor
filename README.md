# Freezer Monitor

Experimental Google Apps Script modules for two-digit freezer display recognition and monitoring.

## Installation

Copy the three `.gs` files into the same private Apps Script project. The `.js` files are offline Node.js tests, not Apps Script source.

## Tests

Run `node test_freezer_cloud_oauth.js` and `node test_freezer_monitor_policy.js` from the repository directory.

## Status

Prototypes only. Live Xiaomi OAuth authorization, fresh image acquisition and decoding, display calibration, scheduling, Sheet writes and notification delivery require integration and validation. No real credentials are included. Do not install production triggers until acceptance testing is complete. No tablet watcher or ECLIPSE dependency is intended in the final cloud architecture.

## Home Assistant camera trial source

`cloud/ha_shadow_worker.py` uses the existing Home Assistant Xiaomi Home session to request a fresh HLS session for `chuangmi.camera.046a01`, fetches the nested playlists and one MPEG-TS segment, decodes one JPEG with FFmpeg, and posts it to Render. This allows capture through the currently signed-in shared account. The helper at `/root/projects/mi360-homeassistant/tools/refresh_mi360_stream.py` reads Home Assistant's stored Xiaomi session; the signed HLS URL is read from a mode-0600 config file and erased from that file immediately, then refreshed for every capture. The worker retries short-lived HLS 404s and rejects an unchanged JPEG fingerprint. Run `python cloud/ha_shadow_worker.py setup` interactively to save only the dedicated Render `FREEZER_HA_SHADOW_API_TOKEN` in `~/.config/freezer-monitor/ha-shadow.json` (directory mode 0700, file mode 0600). `once` sends one frame; `watch` sends every five minutes. The worker stores status and fingerprints in `~/.config/freezer-monitor/ha-shadow.jsonl` (mode 0600), not frames or credentials.

Render keeps one validated frame in memory for up to two minutes. With `FREEZER_CALIBRATION_ENABLED=1`, `FREEZER_HA_SHADOW_ENABLED=1`, and `FREEZER_HA_SOURCE_ENABLED=1`, `/v1/camera/integrated-check` consumes the latest HA frame rather than acquiring an HLS stream. If no fresh HA frame exists, the request fails closed without HLS fallback. The existing Apps Script trial-only output and disabled alert behavior remain unchanged. With `FREEZER_HA_SOURCE_ENABLED` unset, the existing HLS route is unchanged.
