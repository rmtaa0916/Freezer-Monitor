"""Authenticated synthetic session round trip. No Xiaomi calls or real session import."""
import hmac
import json
import re
from session_vault import seal, unseal, VaultError

PATH = "/v1/staging/session-check"
SCOPE = "freezer-staging-v1"
FIXTURE = b"freezer-synthetic-session-v1"
MAX_BODY = 9000

def authorized(header, token):
    if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{64}", token):
        return False
    return isinstance(header, str) and len(header) == 71 and hmac.compare_digest(header, "Bearer " + token)

def check_session(body, key):
    """Pure and idempotent for the same input except random encryption nonce."""
    try:
        if not isinstance(body, bytes) or len(body) > MAX_BODY:
            raise ValueError()
        data = json.loads(body)
        if not isinstance(data, dict) or set(data) != {"request_id","revision","envelope"}:
            raise ValueError()
        rid, rev, envelope = data["request_id"], data["revision"], data["envelope"]
        if not isinstance(rid, str) or not re.fullmatch(r"[0-9a-fA-F-]{36}", rid):
            raise ValueError()
        if type(rev) is not int or not 0 <= rev < 2147483647:
            raise ValueError()
        if rev == 0:
            if envelope is not None:
                raise ValueError()
        elif unseal(envelope, key, SCOPE, rev) != FIXTURE:
            raise ValueError()
        return {"status":"SYNTHETIC_SESSION_OK","request_id":rid,
                "revision":rev+1,"envelope":seal(FIXTURE,key,SCOPE,rev+1),
                "camera_authorized":False,"monitoring_enabled":False}
    except (ValueError, TypeError, VaultError):
        raise ValueError("STAGING_SESSION_REJECTED") from None
