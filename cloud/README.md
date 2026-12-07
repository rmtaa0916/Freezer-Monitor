# Standalone Xiaomi authorization experiment

This is an experimental, one-shot compatibility probe, not a monitoring daemon or production cloud service.

Upstream: https://github.com/slightc/mi_home_cli (mi-home-cli 0.1.3 on PyPI). Verify installation and CLI flags with its help. Use the upstream login flow yourself, only for your own camera. Do not post passwords, tokens, QR login links, device IDs, or stream URLs to GitHub or chat.

In an isolated Python virtual environment install mi-home-cli==0.1.3, then use the upstream `mi auth login --scan` (or browser authorization) in a trusted terminal. Set the correct region using the upstream documented configuration. Verify the authorized camera with `mi device list` locally. Run `python standalone_probe.py --device-id YOUR_CAMERA_ID --authorized-test` once. Only the status is printed. If the CLI flags or action name differ, verify upstream help before another call. No background watcher is started.

A successful address response does not establish live-frame freshness. Do not use this probe to replace a validated freezer alarm. Do not move the local CLI's credentials to a cloud host without a separately approved secure authorization and token renewal plan.

Offline test: `python -m unittest test_standalone_probe.py` from this folder. Tests are simulated, not camera access.

Render deployment is deferred until camera compatibility and secure, durable session renewal have been verified.
