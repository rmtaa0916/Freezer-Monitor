"""Versioned, authenticated encryption for a cloud session envelope.
This module is transport-independent. It never reads real account files,
logs payloads, creates a public endpoint, or obtains account credentials.
"""
import base64
import json
import os
import re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAX_ENVELOPE = 8000
MAX_PAYLOAD = 5500
MAX_REVISION = 2147483647

class VaultError(ValueError):
    pass

def b64(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

def unb64(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise VaultError("INVALID_ENCODING")
    raw = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    if b64(raw) != value:
        raise VaultError("INVALID_ENCODING")
    return raw

def aad(scope, revision):
    if not isinstance(scope, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", scope):
        raise VaultError("INVALID_SCOPE")
    if type(revision) is not int or not 1 <= revision <= MAX_REVISION:
        raise VaultError("INVALID_REVISION")
    return f"freezer-session:v1:{scope}:{revision}".encode("ascii")

def seal(payload, key, scope, revision):
    if not isinstance(key, bytes) or len(key) != 32:
        raise VaultError("INVALID_KEY")
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= MAX_PAYLOAD:
        raise VaultError("INVALID_PAYLOAD_SIZE")
    associated = aad(scope, revision)
    nonce = os.urandom(12)
    cipher = AESGCM(key).encrypt(nonce, payload, associated)
    envelope = json.dumps({"v":1, "rev":revision, "nonce":b64(nonce), "cipher":b64(cipher)}, separators=(",",":"))
    if len(envelope) > MAX_ENVELOPE:
        raise VaultError("ENVELOPE_TOO_LARGE")
    return envelope

def _strict_object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("DUPLICATE_KEY")
        obj[k] = v
    return obj

def _reject_constant(value):
    raise ValueError("INVALID_CONSTANT")

def unseal(envelope, key, scope, expected_revision):
    if not isinstance(key, bytes) or len(key) != 32:
        raise VaultError("INVALID_KEY")
    try:
        associated = aad(scope, expected_revision)
        if not isinstance(envelope, str) or len(envelope) > MAX_ENVELOPE:
            raise ValueError()
        data = json.loads(envelope, object_pairs_hook=_strict_object, parse_constant=_reject_constant)
        if not isinstance(data, dict) or set(data) != {"v","rev","nonce","cipher"}:
            raise ValueError()
        if json.dumps({"v":data["v"],"rev":data["rev"],"nonce":data["nonce"],"cipher":data["cipher"]}, separators=(",", ":")) != envelope:
            raise ValueError()
        if type(data["v"]) is not int or data["v"] != 1 or type(data["rev"]) is not int or data["rev"] != expected_revision:
            raise ValueError()
        nonce, cipher = unb64(data["nonce"]), unb64(data["cipher"])
        if len(nonce) != 12 or not 17 <= len(cipher) <= MAX_PAYLOAD + 16:
            raise ValueError()
        return AESGCM(key).decrypt(nonce, cipher, associated)
    except Exception:
        raise VaultError("SESSION_ENVELOPE_REJECTED") from None
