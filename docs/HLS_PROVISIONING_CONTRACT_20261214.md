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

This is a candidate for the experimental server diagnostic only, not the production capture path. The experimental Apps Script F06 client validates and persists the seven allowlisted provisioning fields and a transport classification in its existing journal. Legacy responses with both fields absent are explicitly marked LEGACY_METADATA_UNAVAILABLE. Partial, contradictory, or unexpected nested fields fail closed. Setup failures use the same bounded transport validation. A failed validation leaves the request DISPATCHED; receipt lookup cannot start another stream. No journal reset or migration is performed. The Render receipt cache is process-local (five-minute TTL); an unknown receipt is not permission to redispatch. Do not enable a flag, deploy, start a stream, or repeat stop-before-start without explicit authorization. No camera freshness, OCR, alerts or recovery success is established by these tests.

Run focused synthetic tests from cloud: python -B -m unittest -v test_hls_provisioning_contract.

Client tests (synthetic service mocks only): `node experiments/source_quality/test_hls_transport_client_f06.cjs`.
