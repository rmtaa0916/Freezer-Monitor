"""Offline-review candidate for manual HLS calibration with a reusable lease.

Not registered as a server route. The existing calibration/check_frame path
must authorize the request, validate the session, and hold CAPTURE_LOCK.
No changes to production scheduler, HLS allowlist or camera settings.
"""
import hashlib
import json
from types import SimpleNamespace

from live_frame_check import (
    AuthData, CaptureSession, CloudApi, TARGET_MODEL, TARGET_NAME,
    candidate_inventory, trusted_hls, extract_calibration_jpeg,
)
from stream_lease import StreamLease

_LEASE = StreamLease()


def provider_ttl(result, address):
    """MIoT service 7 output: address, receiver ID, stream token, expiry."""
    out = result.get('out')
    if (isinstance(out, list) and len(out) == 4 and out[0] == address
            and isinstance(out[1], str) and isinstance(out[2], str)
            and type(out[3]) is int and 10 < out[3] <= 3600):
        return out[3]
    return None


def accepted_jpeg(image):
    return (isinstance(image, bytes) and 4 <= len(image) <= 1000000
            and image.startswith(b'\xff\xd8') and image.endswith(b'\xff\xd9'))


def capture_reusable_hls(payload, did, *, decoder=extract_calibration_jpeg,
                         lease=None):
    """Use only as calibration_sample's capture callback, under its lock."""
    lease = _LEASE if lease is None else lease
    try:
        auth = AuthData.load(payload)
        profile = SimpleNamespace(require_auth=lambda: auth)
        # Scope includes an in-memory session generation fingerprint, never
        # published or logged. A renewed session must acquire a new address.
        generation = hashlib.sha256(json.dumps(
            payload, sort_keys=True, separators=(',', ':')).encode()).digest()
        scope = (did, generation, 'hls', 2)
        with CaptureSession(profile, did, region='sg', timeout=12) as session:
            api = CloudApi(session)
            devices, dids = candidate_inventory(api)
            device = devices.get(did, {})
            if (did not in dids or device.get('model') != TARGET_MODEL or
                    device.get('name') != TARGET_NAME):
                raise ValueError('TARGET_IDENTITY_MISMATCH')
            if device.get('online') is not True:
                raise ValueError('TARGET_OFFLINE')

            def acquire():
                result = api.call_action(did, 7, 1, [2])
                address = trusted_hls(result)
                if str(result.get('did', did)) != did:
                    raise ValueError('TARGET_IDENTITY_MISMATCH')
                return address, provider_ttl(result, address)

            def accept_address(address):
                return trusted_hls({'code': 0, 'out': [address]}) == address

            return lease.sample(scope, acquire=acquire,
                                accept_address=accept_address, decode=decoder,
                                accept_image=accepted_jpeg)
    except Exception:
        lease.invalidate()
        raise


def manual_calibration_with_reuse(data, key):
    """Explicit future integration entry point; not wired into production."""
    from calibration_capture import calibration_sample
    return calibration_sample(data, key, frame_capture=capture_reusable_hls)
