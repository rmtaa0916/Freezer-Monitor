# Render staging

Free Python web service, Singapore. Build: `pip install -r cloud/requirements.txt && python -m unittest discover -s cloud -p 'test_*.py' && mi --help > /dev/null`. Start: `python cloud/health_server.py`.

The public `/health` endpoint reports dependency installation and explicitly marks camera authorization and monitoring disabled. No camera requests, OAuth callbacks, or credential storage are implemented. No scheduled tasks. Free Render storage is ephemeral; a separate approved authorization and durable token renewal design is required before live capture. Do not enter Xiaomi credentials in public source or health endpoints. Free-tier quotas apply, and this is not a validated lab alarm.
