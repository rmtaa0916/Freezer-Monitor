"""Offline Alexa response shape classifier; no network or camera operations.

An address classification is not a trust decision or successful capture.
No address, credential, or device identifier is returned or logged.
"""
import time
from urllib.parse import urlsplit


def _address_kind(value, schemes):
    if not isinstance(value, str) or len(value) > 4096 or any(ord(c) <= 32 or ord(c) == 127 for c in value):
        return 'INVALID'
    if not value:
        return 'ABSENT'
    try:
        url = urlsplit(value)
        if url.scheme not in schemes or not url.hostname or url.fragment:
            return 'INVALID'
        port = url.port
        if port is not None and not 1 <= port <= 65535:
            return 'INVALID'
        if url.username is not None or url.password is not None:
            return 'AUTH_IN_URL_REVIEW_REQUIRED'
        return url.scheme.upper() + '_ADDRESS_PRESENT'
    except ValueError:
        return 'INVALID'


def _ttl_seconds(value, now):
    if type(value) is not int:
        return None
    if 0 <= value <= 3600:
        return value
    # Some cameras advertise a duration but return an absolute Unix expiry.
    if 1_000_000_000 <= value < 10_000_000_000:
        deadline = value
    elif 1_000_000_000_000 <= value < 10_000_000_000_000:
        deadline = value / 1000
    else:
        return None
    remaining = deadline - now
    return int(remaining) if 0 < remaining <= 3600 else None


def _alexa_fields(out):
    if not isinstance(out, list) or len(out) != 3:
        return None
    if not any(isinstance(item, dict) for item in out):
        return tuple(out)
    fields = {}
    for item in out:
        if not isinstance(item, dict):
            return None
        piid = item.get('piid')
        if type(piid) is not int or piid not in (6, 7, 8) or piid in fields or 'value' not in item:
            return None
        fields[piid] = item['value']
    return fields[6], fields[7], fields[8]


def classify_alexa_response(result, expected_device, *, now=None):
    """Classify documented service 8/action 1 output only; never fetch it."""
    if not isinstance(expected_device, str) or not expected_device.isascii() or not expected_device.isdecimal() or not 1 <= len(expected_device) <= 24:
        return {'status': 'EXPECTED_DEVICE_INVALID'}
    if not isinstance(result, dict) or type(result.get('code')) is not int:
        return {'status': 'RESPONSE_INVALID'}
    if result['code'] != 0:
        return {'status': 'ACTION_REJECTED'}
    if 'did' in result and str(result['did']) != expected_device:
        return {'status': 'TARGET_IDENTITY_MISMATCH'}
    for key, expected in [('siid', 8), ('aiid', 1)]:
        if key in result and (type(result[key]) is not int or result[key] != expected):
            return {'status': 'ACTION_ID_MISMATCH'}
    fields = _alexa_fields(result.get('out'))
    if fields is None:
        return {'status': 'RESPONSE_SHAPE_REVIEW_REQUIRED'}
    stream, snapshot, expiration = fields
    ttl = _ttl_seconds(expiration, time.time() if now is None else now)
    if ttl is None:
        return {'status': 'EXPIRATION_INVALID'}
    return {'status': 'RESPONSE_CLASSIFIED',
            'stream': _address_kind(stream, ('rtsp', 'rtsps')),
            'snapshot': _address_kind(snapshot, ('https',)),
            'expiration_seconds': ttl,
            'usable_capture_verified': False}
