"""Offline shape and evidence classification. Never fetch or return an address."""
import hashlib
import math
import re
import time
from urllib.parse import urlsplit

R90_PLACEHOLDER_SHA256 = 'b373b32e091841e15a955bb1c9e7b8d958276deb99c376b1e4a625155c030df2'
HOST = re.compile(r'(?=.{1,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?\Z', re.ASCII)


def _address_kind(value, schemes, allowed_hosts):
    if value == '':
        return 'ABSENT'
    if not isinstance(value, str) or len(value) > 4096 or not value.isascii() or any(ord(c) <= 32 or ord(c) == 127 for c in value) or '\\' in value:
        return 'INVALID'
    try:
        url = urlsplit(value)
        if url.scheme not in schemes or not url.hostname or url.fragment or not HOST.fullmatch(url.hostname):
            return 'INVALID'
        if url.username is not None or url.password is not None:
            return 'AUTH_IN_URL_REVIEW_REQUIRED'
        default = {'http': 80, 'https': 443, 'rtsp': 554, 'rtsps': 322}[url.scheme]
        if url.port not in (None, default) or url.netloc.lower() not in (url.hostname, f'{url.hostname}:{default}'):
            return 'INVALID'
        if url.hostname not in allowed_hosts:
            return 'HOST_NOT_ALLOWLISTED'
        return 'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED' if url.scheme == 'http' else url.scheme.upper() + '_ADDRESS_PRESENT'
    except (TypeError, ValueError):
        return 'INVALID'


def _ttl_seconds(value, now):
    if type(value) is not int or type(now) not in (int, float) or not math.isfinite(now) or now < 0:
        return None
    if 1 <= value <= 3600:
        return value
    if 1_000_000_000_000 <= value < 10_000_000_000_000:
        remaining = value / 1000 - now
    elif 1_000_000_000 <= value < 10_000_000_000:
        remaining = value - now
    else:
        return None
    return math.floor(remaining) if 1 <= remaining <= 3600 else None


def _alexa_fields(out):
    if not isinstance(out, list) or len(out) != 3:
        return None
    if not any(isinstance(item, dict) for item in out):
        return tuple(out)
    fields = {}
    for item in out:
        if not isinstance(item, dict) or set(item) != {'piid', 'value'}:
            return None
        piid = item['piid']
        if type(piid) is not int or piid not in (6, 7, 8) or piid in fields:
            return None
        fields[piid] = item['value']
    return fields[6], fields[7], fields[8]


def classify_alexa_response(result, expected_device, *, now=None, allowed_hosts=()):
    """Exact-host allowlist, default deny; HTTP is review-only, never fetched."""
    if not isinstance(expected_device, str) or not re.fullmatch(r'[0-9]{1,24}', expected_device):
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
    if not isinstance(allowed_hosts, (tuple, list, set, frozenset)) or any(not isinstance(h, str) or not HOST.fullmatch(h) for h in allowed_hosts):
        return {'status': 'HOST_ALLOWLIST_INVALID'}
    fields = _alexa_fields(result.get('out'))
    if fields is None:
        return {'status': 'RESPONSE_SHAPE_REVIEW_REQUIRED'}
    stream, snapshot, expiry = fields
    ttl = _ttl_seconds(expiry, time.time() if now is None else now)
    if ttl is None:
        return {'status': 'EXPIRATION_INVALID'}
    return {'status': 'RESPONSE_CLASSIFIED',
            'stream': _address_kind(stream, ('rtsp', 'rtsps'), allowed_hosts),
            'snapshot': _address_kind(snapshot, ('http', 'https'), allowed_hosts),
            'expiration_seconds': ttl, 'usable_capture_verified': False,
            'fresh_frame_verified': False, 'monitoring_enabled': False}


def classify_evidence_digest(sha256):
    """Known R90 rejection only. Unknown images are never verified by this gate."""
    if not isinstance(sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', sha256):
        status = 'EVIDENCE_DIGEST_INVALID'
    elif sha256 == R90_PLACEHOLDER_SHA256:
        status = 'NON_CAMERA_PLACEHOLDER_IMAGE'
    else:
        status = 'CAMERA_CONTENT_UNVERIFIED'
    return {'status': status, 'usable_capture_verified': False,
            'fresh_frame_verified': False, 'reading': None}


def classify_snapshot_evidence(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= 4_000_000:
        return classify_evidence_digest(None)
    return classify_evidence_digest(hashlib.sha256(raw).hexdigest())
