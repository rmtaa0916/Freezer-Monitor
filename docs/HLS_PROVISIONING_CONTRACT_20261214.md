# HLS provisioning contract candidate — 14 December 2026

Offline candidate derived from transport diagnostic commit 697b4ebd17795160dea2e6b46772764638a0ee8d. No production enablement.

## Evidence

Bridge receipt cw_single_hls_transport_comparison_20261214_w17: identity MATCH, one stream start, direct HTTPS 404 (390 ms), FFmpeg UPSTREAM_NOT_FOUND (1342 ms), no valid playlist or JPEG, stop confirmed. The previous Render diagnostic also observed playlist-stage 404. This establishes a transport/provisioning failure, not the reason the provider returns 404.

## Contract and correction

The model's MIoT service 7 action 1 returns properties 5/6/7/8: stream address, receiver, stream authorization token and expiration. The existing URL scan discards metadata and cannot identify an expired issued URL. The experimental diagnostic now validates the exact positional or tagged output shape, preserves the original trusted HTTPS URL, classifies expiration (duration or absolute seconds/milliseconds), rejects expired or near-expiry issuance, and reports only sanitized status and presence indicators. A single legacy URL is explicitly marked expiration-unverified. Missing expiry is not inferred. No token is sent to a new host or appended to the URL. A provider 404 is not transformed into success.

References:
- https://home.miot-spec.com/spec/chuangmi.camera.046a01
- https://github.com/al-one/hass-xiaomi-miot/blob/master/custom_components/xiaomi_miot/camera.py
- https://github.com/slightc/mi_home_cli/blob/v0.1.3/src/mi_home_cli/cli/prop.py

This is a candidate for the experimental server diagnostic only, not the production capture path. The existing Apps Script F06 client does not yet persist these new metadata fields; the candidate emits them in the server result and sanitized diagnostic log. Before another live test, review how the result is retrieved, including the Apps Script journal guard. Do not enable a flag, deploy, start a stream, or repeat stop-before-start without explicit authorization. No camera freshness, OCR, alerts or recovery success is established by these tests.

Run focused synthetic tests from cloud: python -B -m unittest -v test_hls_provisioning_contract.
