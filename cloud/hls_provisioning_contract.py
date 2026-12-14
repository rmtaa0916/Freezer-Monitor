"""Offline-testable service 7/action 1 provisioning contract.

No network, logging, auth refresh, stream actions, or persistence here.
Only the URL stays in the caller's memory. Receiver IDs and tokens are never
returned in the evidence dict. Preserve provider-issued URL bytes exactly.
"""
import math
from urllib.parse import urlsplit

FIELDS = (5, 6, 7, 8)
GUARD_SECONDS = 10
MAX_TTL_SECONDS = 3600


def _expiry(value, received_at, now):
    if value is None:
        return "MISSING", "UNVERIFIED", None
    if type(value) is not int or value < 0:
        return "INVALID", "UNVERIFIED", None
    if value <= MAX_TTL_SECONDS:
        kind, deadline = "DURATION_SECONDS", received_at + value
    elif 1_000_000_000 <= value < 10_000_000_000:
        kind, deadline = "UNIX_SECONDS", value
    elif 1_000_000_000_000 <= value < 10_000_000_000_000:
        kind, deadline = "UNIX_MILLISECONDS", value / 1000
    else:
        return "INVALID", "UNVERIFIED", None
    remaining = math.floor(deadline - now)
    if remaining > MAX_TTL_SECONDS:
        return kind, "OUT_OF_RANGE", None
    if remaining <= 0:
        return kind, "EXPIRED", 0
    if remaining <= GUARD_SECONDS:
        return kind, "NEAR_EXPIRY", remaining
    return kind, "READY", remaining


def _trusted_url(value):
    if not isinstance(value, str) or not value or len(value) > 4096 or any(ord(c) <= 32 or ord(c) == 127 for c in value):
        return False
    try:
        p = urlsplit(value)
        h = p.hostname or ""
        return (p.scheme == "https" and
                (h == "livestreaming.io.mi.com" or h.endswith(".livestreaming.io.mi.com")) and
                p.username is None and p.password is None and
                p.port in (None, 443) and not p.fragment and p.path.endswith(".m3u8"))
    except ValueError:
        return False


def inspect_provisioning(result, expected_did, *, received_at, now):
    """Return (admitted URL or None, strictly non-secret evidence).

    Explicit service outputs support both positional and property-ID tagged
    responses. A single legacy URL is recognized but expiry remains unknown.
    Never infer a token, rewrite a signed URL, or guess missing output fields.
    Reject expired/near-expiry and contradictory or invalid full contracts.
    """
    e = dict(provisioning_status="RESPONSE_INVALID", response_shape="UNKNOWN",
             expiration_kind="MISSING", expiration_state="UNVERIFIED",
             expiration_remaining_s=None, receiver_present=False,
             stream_token_present=False)
    def reject(status):
        e["provisioning_status"] = status
        return None, e
    if not isinstance(expected_did, str) or not expected_did.isascii() or not expected_did.isdecimal() or not 1 <= len(expected_did) <= 24:
        return reject("EXPECTED_DEVICE_INVALID")
    if (not isinstance(result, dict) or type(result.get("code")) is not int
            or not all(type(t) in (int, float) and math.isfinite(t) for t in (received_at, now))
            or now < received_at):
        return reject("RESPONSE_INVALID")
    if result["code"] != 0:
        return reject("ACTION_REJECTED")
    if "did" in result and str(result["did"]) != expected_did:
        return reject("TARGET_IDENTITY_MISMATCH")
    for k, v in (("siid", 7), ("aiid", 1)):
        if k in result and (type(result[k]) is not int or result[k] != v):
            return reject("ACTION_ID_MISMATCH")
    out = result.get("out")
    if not isinstance(out, list):
        return reject("RESPONSE_SHAPE_REVIEW_REQUIRED")
    if len(out) == 1 and isinstance(out[0], str):
        url, receiver, token, expiration = out[0], None, None, None
        e["response_shape"] = "LEGACY_URL_ONLY"
    elif len(out) == 4 and all(not isinstance(x, dict) for x in out):
        url, receiver, token, expiration = out
        e["response_shape"] = "POSITIONAL"
    elif len(out) == 4 and all(isinstance(x, dict) for x in out):
        fields = {}
        for item in out:
            piid = item.get("piid")
            if type(piid) is not int or piid not in FIELDS or piid in fields or "value" not in item:
                return reject("RESPONSE_SHAPE_REVIEW_REQUIRED")
            fields[piid] = item["value"]
        url, receiver, token, expiration = (fields[i] for i in FIELDS)
        e["response_shape"] = "TAGGED"
    else:
        return reject("RESPONSE_SHAPE_REVIEW_REQUIRED")
    if not _trusted_url(url):
        return reject("UNTRUSTED_STREAM_ADDRESS")
    if receiver is not None and not isinstance(receiver, str) or token is not None and not isinstance(token, str):
        return reject("RESPONSE_FIELD_TYPE_INVALID")
    # Never silently accept two plausible URLs in different output fields.
    if _trusted_url(receiver) or _trusted_url(token):
        return reject("AMBIGUOUS_STREAM_ADDRESS")
    e["receiver_present"] = bool(receiver)
    e["stream_token_present"] = bool(token)
    kind, state, ttl = _expiry(expiration, received_at, now)
    e.update(expiration_kind=kind, expiration_state=state, expiration_remaining_s=ttl)
    if state in ("EXPIRED", "NEAR_EXPIRY"):
        return reject("STREAM_EXPIRATION_GUARD")
    if state == "OUT_OF_RANGE" or kind == "INVALID":
        return reject("EXPIRATION_INVALID")
    e["provisioning_status"] = "READY" if state == "READY" else "EXPIRATION_UNVERIFIED"
    return url, e


def classify_transport(evidence, https_status, playlist_valid, ffmpeg_status):
    """Do not equate a valid URL, playlist or decoded JPEG with fresh data."""
    if evidence.get("provisioning_status") not in ("READY", "EXPIRATION_UNVERIFIED"):
        return "PROVISIONING_REJECTED"
    if https_status == 404 and ffmpeg_status == "UPSTREAM_NOT_FOUND":
        return ("UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING"
                if evidence.get("expiration_state") == "READY"
                else "UPSTREAM_PLAYLIST_404_EXPIRATION_UNVERIFIED")
    if https_status == 200 and playlist_valid is True:
        return ("PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED"
                if ffmpeg_status == "JPEG_DECODED"
                else "PLAYLIST_OK_DECODER_NOT_VERIFIED")
    return "TRANSPORT_UNRESOLVED"
