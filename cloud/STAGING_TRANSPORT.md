# Private synthetic round-trip

No camera access or real session import. The staging endpoint is disabled until two distinct 64-character lowercase hex secrets are set privately in Render's environment:
- FREEZER_STAGING_API_TOKEN
- FREEZER_STAGING_VAULT_KEY

Generate each independently with a cryptographic random generator (for example, openssl rand -hex 32 in a trusted terminal). Do not use the examples in tests as real keys. Do not send either value in chat, put it in GitHub, or place it in a URL. In Apps Script, copy only the API token into the matching Script Property FREEZER_STAGING_API_TOKEN. Never copy the vault key there. Restrict access to both projects.

Add freezer_session_store.gs and freezer_staging_transport.gs to the existing private Apps Script project. Run freezerTestCloudSessionRoundTrip manually. It initializes a synthetic encrypted envelope in the separate FREEZER_STAGING_ENVELOPE_V1 property. The next manual run must recover it and increment the revision. It logs only status and revision. There are no triggers, camera requests or temperature writes.

After a verified Render restart (same environment keys), repeat the manual run: revision must advance by exactly one. Any rejection or lost state is a failure to investigate, not a valid reading. Do not silently reset an envelope. The server's synthetic endpoint accepts only a fixed invented payload and never processes Xiaomi credentials.

The real session bootstrap, OAuth identity and token schema, automatic renewal and rotation crash recovery still require integration and validation. Render free-tier quotas apply. No paid storage needed for this staging test.
